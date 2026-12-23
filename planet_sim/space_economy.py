"""
planet_sim/space_economy.py
Deterministic Solar-System Space Economy Engine (100% Torch-Free, Zero-LLM in Ticks).

Distilled directly from the 23 Isaac Arthur Space Economies transcripts and coupled
to `planet_sim/space_economy_spec.json` + archived SVD semantic run
`prior_embeddings/runs/isaac_arthur_space_economies_20261214_222932`.

Implements:
  1. Gravity-Well Asymmetry & Tsiolkovsky Shadow Prices:
       - Exact rocket-equation mass ratios R = exp(dv / (Isp * g0))
       - LEO (9.4 km/s), GEO (12.0 km/s), 1g Escape (11.2 km/s) vs Lunar Orbit (1.6 km/s),
         Lunar Escape (2.4 km/s), EML1/NRHO (0.25 km/s), NEA (5 km/s, R~2.9) vs Main Belt (15 km/s, R~20)
       - Shadow price of Earth/Qamar launch ($2M/ton reusable heavy lift -> $300k/ton tower-catch
         -> $10k-$45k/ton Dual Space Architecture megastructures)
  2. Reusability–Traffic–Turnaround Flywheel & Dual Space Architecture:
       - Booster amortization ($60M / N_flights + $3M refurb + $5M payload-penalty opportunity)
       - v^2 orbital upper-stage reentry asymmetry, chopstick Catch-Tower payload/cadence gain
         vs single-pad failure concentration, and persistent expendable deep-space probe share
       - Fixed-infrastructure launcher amortization (62.5 MJ/kg escape floor, v^2 = 2ad track scaling,
         lunar mass drivers, skyhooks/rotovators, 2x-GEO whip space elevators, orbital rings)
         Solved via `scipy.optimize.brentq` break-even throughput & complementary rocket floor share
  3. ISRU, Cislunar K-Factor Propellant Arbitrage, & Stoichiometric Symbiosis:
       - K-factor = C_delivered_depot_ISRU / C_earth_launch ("sell propellant first" when K < 1.0)
       - Space-Elevator / Lunar-ISRU paradox (cheap Earth megastructures narrow K-factor fuel shield
         while exploding orbital tourism/shipyard demand)
       - Molten-regolith electrolysis O2 byproduct + outer-system/cometary ammonia oxidation
         (2 NH3 + 1.5 O2 -> N2 + 3 H2O) supplying make-up buffer N2 & H2O into CELSS habitats
         while preserving strict mass conservation
  4. Value–Mass Inversion, Loss-Leader Bootstrapping, Market Gluts, & Paraterraforming:
       - Co-located 24/7 Orbital Solar + AI Compute Data Centers (bounded by Stefan-Boltzmann
         radiative waste-heat ceiling Q_rad = eps * sigma * A * T^4), Zero-G Semiconductors/ZBLAN,
         and NEA Precious-Metal Pods ($124M/t spot vs $62M/t discounted FOB pod departure)
       - Commodity market-glut price compression pivoting space mining to $10,000/ton orbital steel
       - Paraterraforming tunnel/slag real-estate conversion averting mining ghost-town collapse
  5. Multi-Tier Time-vs.-Delta-v Logistics Network (`networkx.DiGraph` + `scipy.optimize.linprog`):
       - `fast_crew_priority` (chemical/NTR), `standard_tug_cycler` (Aldrin cyclers & SEP/NEP tugs),
         and `slow_bulk_ballistic` (weak-stability capture & decade-scale gigaton megafreighters)
  6. Institutional Chokepoints, OpenFisca Statutes, `python-constraint` CSP, & Z3/SAT Invariants:
       - OpenFisca-style royalties, port tariffs, automation/compute levies, & commons dividends
       - `python-constraint` multi-jurisdiction tariff/dividend compromise solver
       - Z3 / SymPy SAT verification of anti-chokepoint life-support/docking invariants, anti-scrip
         prohibitions, radiator waste-heat conservation, and dual-use mass-driver safeguards
       - Post-scarcity positional scarcity migration (GEO/L1 slots, time, attention, provenance,
         legitimacy) and post-scarcity black markets
"""

from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import brentq, linprog

try:
    from engine.repo_loader import init_refinement_repos
    from prior_loader import PriorEmbeddingSpace, get_prior_space
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos
    from planet_sim.prior_loader import PriorEmbeddingSpace, get_prior_space

init_refinement_repos()

import constraint
import networkx as nx
from rdflib import Literal
from rdflib.namespace import RDF, RDFS

try:
    import z3 as _z3
    _HAS_Z3 = True
except Exception:
    _HAS_Z3 = False
    try:
        from sympy import symbols
        from sympy.logic.boolalg import And, Implies, Not, Or
        from sympy.logic.inference import satisfiable
        _HAS_SYMPY_SAT = True
    except Exception:
        _HAS_SYMPY_SAT = False


G0_MS2: float = 9.80665
ISAAC_ARTHUR_RUN_TAG: str = "isaac_arthur_space_economies_20261214_222932"


def load_space_economy_spec(spec_path: str | Path | None = None) -> dict[str, dict[str, Any]]:
    """Loads parameter records keyed by `name` from `planet_sim/space_economy_spec.json`."""
    path = Path(spec_path) if spec_path else (Path(__file__).resolve().parent / "space_economy_spec.json")
    if not path.is_file():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return {p["name"]: p for p in raw.get("parameters", []) if "name" in p}


def tsiolkovsky_mass_ratio(dv_kms: float, isp_sec: float = 450.0) -> float:
    """Computes exact Tsiolkovsky mass ratio R = m0 / mf = exp(dv / (Isp * g0))."""
    ve_kms = max(0.5, float(isp_sec) * G0_MS2 * 1e-3)
    return float(math.exp(min(6.5, max(0.0, float(dv_kms)) / ve_kms)))


# =============================================================================
# 1. Z3 / SymPy SAT & python-constraint Constitutional / Conservation Verifiers
# =============================================================================

def verify_space_economy_invariants_sat(
    chokepoint_monopoly_index: float,
    monopoly_ceiling: float,
    company_scrip_active: bool,
    waqf_or_commons_protected: bool,
    compute_thermal_mw: float,
    radiator_capacity_mw: float,
    min_depot_propellant_tons: float,
    mass_driver_active: bool,
    mass_driver_escrowed: bool,
) -> dict[str, Any]:
    """
    Formally verifies hard physical conservation and anti-chokepoint constitutional
    invariants using Z3 (with SymPy DPLL SAT / deterministic boolean fallback):
      I1. Anti-Chokepoint & Anti-Scrip Commons Invariant:
            ~(waqf_or_commons_protected & (chokepoint_exceeded | company_scrip_active))
      I2. Radiative Waste-Heat & Propellant Conservation Invariant:
            heat_balanced & propellant_non_negative
      I3. Dual-Use Kinetic Mass-Driver Safeguard Invariant:
            mass_driver_active -> mass_driver_escrowed
    """
    chokepoint_exceeded = bool(chokepoint_monopoly_index > monopoly_ceiling)
    heat_balanced = bool(compute_thermal_mw <= radiator_capacity_mw + 1e-4)
    propellant_non_neg = bool(min_depot_propellant_tons >= -1e-6)

    if _HAS_Z3:
        backend = "z3"
        s = _z3.Solver()
        b_choke, b_scrip, b_comm = _z3.Bools("b_choke b_scrip b_comm")
        b_heat, b_prop, b_md, b_esc = _z3.Bools("b_heat b_prop b_md b_esc")

        s.add(b_choke == chokepoint_exceeded)
        s.add(b_scrip == company_scrip_active)
        s.add(b_comm == waqf_or_commons_protected)
        s.add(b_heat == heat_balanced)
        s.add(b_prop == propellant_non_neg)
        s.add(b_md == mass_driver_active)
        s.add(b_esc == mass_driver_escrowed)

        # Hard Invariants
        s.add(_z3.Not(_z3.And(b_comm, _z3.Or(b_choke, b_scrip))))
        s.add(b_heat)
        s.add(b_prop)
        s.add(_z3.Implies(b_md, b_esc))

        admissible = (s.check() == _z3.sat)
    elif _HAS_SYMPY_SAT:
        backend = "sympy_dpll_sat"
        b_choke, b_scrip, b_comm, b_heat, b_prop, b_md, b_esc = symbols(
            "b_choke b_scrip b_comm b_heat b_prop b_md b_esc"
        )
        formula = And(
            b_choke if chokepoint_exceeded else Not(b_choke),
            b_scrip if company_scrip_active else Not(b_scrip),
            b_comm if waqf_or_commons_protected else Not(b_comm),
            b_heat if heat_balanced else Not(b_heat),
            b_prop if propellant_non_neg else Not(b_prop),
            b_md if mass_driver_active else Not(b_md),
            b_esc if mass_driver_escrowed else Not(b_esc),
            Not(And(b_comm, Or(b_choke, b_scrip))),
            b_heat,
            b_prop,
            Implies(b_md, b_esc),
        )
        admissible = bool(satisfiable(formula))
    else:
        backend = "boolean_fallback"
        admissible = (
            not (waqf_or_commons_protected and (chokepoint_exceeded or company_scrip_active))
            and heat_balanced
            and propellant_non_neg
            and ((not mass_driver_active) or mass_driver_escrowed)
        )

    violations: list[str] = []
    if waqf_or_commons_protected and (chokepoint_exceeded or company_scrip_active):
        violations.append("chokepoint_or_scrip_enclosure_struck_down")
    if not heat_balanced:
        violations.append("radiator_thermal_overload")
    if not propellant_non_neg:
        violations.append("negative_propellant_ledger")
    if mass_driver_active and not mass_driver_escrowed:
        violations.append("unescrowed_kinetic_mass_driver")

    return {
        "admissible": admissible,
        "solver_backend": backend,
        "chokepoint_exceeded": chokepoint_exceeded,
        "heat_balanced": heat_balanced,
        "propellant_non_negative": propellant_non_neg,
        "violations": violations,
    }


def solve_charter_tariff_csp(
    corp_share: float,
    commons_share: float,
    autonomy_share: float,
    high_scarcity: bool,
) -> dict[str, float]:
    """
    Uses `python-constraint` to solve an admissible OpenFisca fiscal schedule
    `(port_tariff, extraction_royalty, commons_dividend, automation_levy)`
    reconciling syndicate capex recovery, life-support commons protection, and
    autonomous colonial fiscal retention.
    """
    problem = constraint.Problem()
    # Discrete basis-point percentages (e.g. 4 -> 0.04)
    problem.addVariable("tariff", [2, 5, 9, 14, 20])
    problem.addVariable("royalty", [3, 6, 10, 15])
    problem.addVariable("dividend", [2, 6, 12, 18, 24])
    problem.addVariable("auto_levy", [2, 5, 10, 16])

    # Constraint 1: Fiscal solvency — dividend cannot exceed royalty + auto_levy + 0.5*tariff + 4
    problem.addConstraint(
        lambda t, r, d, a: d <= (r + a + t // 2 + 4),
        ("tariff", "royalty", "dividend", "auto_levy"),
    )
    # Constraint 2: High CELSS scarcity caps port tariffs to prevent hoarding/inflation spirals
    if high_scarcity:
        problem.addConstraint(lambda t: t <= 9, ("tariff",))
    # Constraint 3: Strong Waqf/Commons share mandates minimum universal dividend floor
    if commons_share >= 0.28:
        problem.addConstraint(lambda d: d >= 12, ("dividend",))
    # Constraint 4: Strong Plurinational autonomy caps metropolitan extraction royalty
    if autonomy_share >= 0.32:
        problem.addConstraint(lambda r: r <= 10, ("royalty",))

    solutions = problem.getSolutions()
    if not solutions:
        return {
            "port_tariff": 0.05,
            "extraction_royalty": 0.06,
            "commons_dividend": 0.08,
            "automation_levy": 0.05,
        }

    # Score admissible solutions by jurisdictional weight alignment
    def _utility(sol: dict[str, int]) -> float:
        return (
            corp_share * (0.6 * sol["tariff"] - 0.5 * sol["royalty"] - 0.4 * sol["auto_levy"])
            + commons_share * (1.1 * sol["dividend"] + 0.5 * sol["auto_levy"] - 0.7 * sol["tariff"])
            + autonomy_share * (-0.8 * sol["royalty"] + 0.4 * sol["dividend"])
        )

    best = max(solutions, key=_utility)
    return {
        "port_tariff": round(best["tariff"] / 100.0, 3),
        "extraction_royalty": round(best["royalty"] / 100.0, 3),
        "commons_dividend": round(best["dividend"] / 100.0, 3),
        "automation_levy": round(best["auto_levy"] / 100.0, 3),
    }


# =============================================================================
# 2. Data Structures for Launch Architecture, Orbital Compute, & Trade
# =============================================================================

@dataclass
class LaunchArchitectureState:
    dominant_mode: str = "pre_orbital"
    active_modes: list[str] = field(default_factory=list)
    shadow_launch_cost_usd_per_ton: float = 6_500_000.0
    lunar_lift_cost_usd_per_ton: float = 1_200_000.0
    annual_earth_launch_tons: float = 0.0
    annual_offworld_isru_tons: float = 0.0
    flights_per_booster_life: float = 1.0
    turnaround_days: float = 90.0
    tower_catch_active: bool = False
    single_pad_concentration_risk: float = 0.05
    megastructure_breakeven_tons_yr: float = 250_000.0
    megastructure_amortized: bool = False
    modal_shares: dict[str, float] = field(default_factory=lambda: {
        "expendable_probe": 1.0,
        "reusable_booster": 0.0,
        "tower_catch_heavy": 0.0,
        "lunar_mass_driver": 0.0,
        "skyhook_rotovator": 0.0,
        "space_elevator_ring": 0.0,
    })

    def to_dict(self) -> dict[str, Any]:
        return {
            "dominant_mode": self.dominant_mode,
            "active_modes": list(self.active_modes),
            "shadow_launch_cost_usd_per_ton": round(self.shadow_launch_cost_usd_per_ton, 0),
            "lunar_lift_cost_usd_per_ton": round(self.lunar_lift_cost_usd_per_ton, 0),
            "annual_earth_launch_tons": round(self.annual_earth_launch_tons, 1),
            "annual_offworld_isru_tons": round(self.annual_offworld_isru_tons, 1),
            "flights_per_booster_life": round(self.flights_per_booster_life, 1),
            "turnaround_days": round(self.turnaround_days, 2),
            "tower_catch_active": self.tower_catch_active,
            "single_pad_concentration_risk": round(self.single_pad_concentration_risk, 3),
            "megastructure_breakeven_tons_yr": round(self.megastructure_breakeven_tons_yr, 0),
            "megastructure_amortized": self.megastructure_amortized,
            "modal_shares": {k: round(v, 3) for k, v in self.modal_shares.items()},
        }


@dataclass
class OrbitalComputeAndHeatState:
    orbital_solar_gw: float = 0.0
    orbital_compute_gw: float = 0.0
    radiator_area_km2: float = 0.0
    radiator_capacity_mw: float = 0.0
    compute_thermal_load_mw: float = 0.0
    heat_utilization_ratio: float = 0.0
    terrestrial_grid_offload_share: float = 0.0
    zero_g_semiconductor_bonus: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "orbital_solar_gw": round(self.orbital_solar_gw, 3),
            "orbital_compute_gw": round(self.orbital_compute_gw, 3),
            "radiator_area_km2": round(self.radiator_area_km2, 4),
            "radiator_capacity_mw": round(self.radiator_capacity_mw, 2),
            "compute_thermal_load_mw": round(self.compute_thermal_load_mw, 2),
            "heat_utilization_ratio": round(self.heat_utilization_ratio, 3),
            "terrestrial_grid_offload_share": round(self.terrestrial_grid_offload_share, 3),
            "zero_g_semiconductor_bonus": round(self.zero_g_semiconductor_bonus, 3),
        }


# =============================================================================
# 3. Master Solar-System Space Economy Engine
# =============================================================================

class SpaceEconomyEngine:
    """
    Deterministic, torch-free solar-system political-economy orchestrator
    coupling gravity-well shadow prices, launch flywheels, Dual Space Architecture
    megastructures, K-factor propellant arbitrage, stoichiometric volatile symbiosis,
    radiative waste-heat compute limits, market gluts, chokepoint trust-busting,
    and post-scarcity black markets.
    """

    def __init__(
        self,
        seed: int = 42,
        spec_path: str | Path | None = None,
        prior_space: PriorEmbeddingSpace | None = None,
        prior_run_tag: str | None = None,
    ):
        self.seed = seed
        self.rng = np.random.default_rng(seed + 8823)
        self.spec: dict[str, dict[str, Any]] = load_space_economy_spec(spec_path)
        self.corpus_run_tag: str = prior_run_tag or (prior_space.active_run_tag if prior_space else ISAAC_ARTHUR_RUN_TAG)
        self.corpus_prior: PriorEmbeddingSpace | None = prior_space if prior_space is not None else self._load_corpus_prior(self.corpus_run_tag)

        # Core Subsystem States
        self.launch = LaunchArchitectureState()
        self.compute_heat = OrbitalComputeAndHeatState()
        self.supply_graph = nx.DiGraph()

        # K-Factor, Arbitrage, & Volatile Symbiosis
        self.cislunar_k_factor: float = 2.40
        self.fuel_arbitrage_active: bool = False
        self.megastructure_isru_erosion: float = 0.0
        self.regolith_o2_byproduct_tons_yr: float = 0.0
        self.ammonia_imported_tons_yr: float = 0.0
        self.synthesized_buffer_n2_tons_yr: float = 0.0
        self.synthesized_water_tons_yr: float = 0.0
        self.earth_vitamin_imports_tons_yr: float = 0.0

        # Value-Mass Inversion, Precious-Metal Glut, & Industrial Steel Pivot
        self.precious_metal_spot_musd_per_ton: float = self._p("nea_gold_spot_price_musd_per_ton", 124.0)
        self.precious_metal_fob_musd_per_ton: float = 62.0
        self.precious_metal_glut_index: float = 0.0
        self.in_space_steel_price_usd_per_ton: float = 450_000.0
        self.zero_g_high_value_exports_musd_yr: float = 0.0
        self.paraterraformed_real_estate_index: dict[str, float] = {}
        self.ghost_town_risk_by_body: dict[str, float] = {}

        # Multi-Tier Logistics & LP Trade Flows
        self.tier_tonnage_shares: dict[str, float] = {
            "fast_crew_priority": 1.0,
            "standard_tug_cycler": 0.0,
            "slow_bulk_ballistic": 0.0,
        }
        self.active_supply_flows: list[dict[str, Any]] = []
        self.total_interhub_trade_tons_yr: float = 0.0

        # Institutional Scale, OpenFisca Statutes, Chokepoints, & Post-Scarcity
        self.fiscal_statutes: dict[str, float] = {
            "port_tariff": 0.05,
            "extraction_royalty": 0.06,
            "commons_dividend": 0.06,
            "automation_levy": 0.05,
        }
        self.chokepoint_monopoly_index: float = 0.08
        self.chokepoint_regime: str = "unregulated_first_degree_pd"
        self.chokepoint_first_degree_surplus_capture: float = 0.0
        self.endogenous_discount_rate: float = 0.05
        self.company_scrip_prevalence: float = 0.0
        self.autarky_hoarding_index: float = 0.0
        self.trust_bust_count: int = 0
        self.last_sat_audit: dict[str, Any] = {
            "admissible": True,
            "solver_backend": "z3" if _HAS_Z3 else "sympy_dpll_sat",
            "violations": [],
        }

        self.post_scarcity_index: float = 0.0
        self.positional_scarcities: dict[str, float] = {
            "prime_orbital_slots": 0.05,
            "human_attention_and_time": 0.10,
            "verified_provenance_authorship": 0.08,
            "compute_latency_priority": 0.06,
            "jurisdictional_legitimacy": 0.12,
        }
        self.post_scarcity_black_market_index: float = 0.02
        self.dominant_black_market_sector: str = "none"

        # Milestone latches (deduplicated historical events)
        self._logged_milestones: set[str] = set()
        self.history: list[dict[str, Any]] = []
        self._last_hist_year: float = -10.0

    # -------------------------------------------------------------------------
    # Pickle serialization hooks for fast `.simworld` snapshots
    # -------------------------------------------------------------------------

    def __getstate__(self) -> dict[str, Any]:
        state = self.__dict__.copy()
        state["corpus_prior"] = None
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        self.__dict__.update(state)
        self.corpus_prior = self._load_corpus_prior(getattr(self, "corpus_run_tag", ISAAC_ARTHUR_RUN_TAG))

    @staticmethod
    def _load_corpus_prior(run_tag: str | None = None) -> PriorEmbeddingSpace | None:
        tag = run_tag or ISAAC_ARTHUR_RUN_TAG
        try:
            return get_prior_space(run_tag=tag)
        except Exception:
            try:
                return get_prior_space(run_tag=ISAAC_ARTHUR_RUN_TAG)
            except Exception:
                try:
                    return get_prior_space()
                except Exception:
                    return None

    def _p(self, name: str, fallback: float) -> float:
        rec = self.spec.get(name)
        if rec and "default" in rec:
            return float(rec["default"])
        return float(fallback)

    def _retrieve_corpus_precedent(self, tradition: str = "science_cosmos_paradigms") -> dict[str, str]:
        """Deterministic, zero-LLM cosine lookup against the 23-episode SVD embedding space."""
        if self.corpus_prior is None:
            return {"source_file": "The Moon Economy_Building Industry Between Earth and Moon.txt", "excerpt": ""}
        try:
            q_vec = self.corpus_prior.get_tradition_centroid(tradition)
            top = self.corpus_prior.top_matching_concepts(q_vec, top_k=1)
            if top:
                return {
                    "id": str(top[0].get("id", "")),
                    "source_file": str(top[0].get("source_file", "")),
                    "excerpt": str(top[0].get("excerpt", ""))[:220],
                }
        except Exception:
            pass
        return {"source_file": "The Space Mining Boom - How Resources Will Shape the Future Economy.txt", "excerpt": ""}

    # -------------------------------------------------------------------------
    # 1. Reusability Flywheel & Dual Space Architecture Megastructure Solver
    # -------------------------------------------------------------------------

    def step_launch_flywheel_and_megastructures(
        self,
        population: float,
        real_wage: float,
        tech: Any,
        solar_system: Any,
        endogenous_discount_rate: float = 0.05,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        unlocked: set[str] = set(tech.unlocked)
        t_lvl = float(tech.total_tech_level)

        space_awake = (
            "rocketry" in unlocked
            or "space_elev" in unlocked
            or len(solar_system.colonies) > 0
            or t_lvl >= 0.85
        )
        if not space_awake:
            self.launch.dominant_mode = "pre_orbital"
            self.launch.active_modes = []
            self.launch.shadow_launch_cost_usd_per_ton = 6_500_000.0
            self.launch.annual_earth_launch_tons = 0.0
            return events

        has_computers = "computers" in unlocked or "ai" in unlocked
        has_materials = "steel" in unlocked or "nanotech" in unlocked or "smart_matter" in unlocked
        has_mass_driver = "orbital_mass_driver" in unlocked or ("electricity" in unlocked and "cislunar_depot" in solar_system.colonies)
        has_skyhook = ("nanotech" in unlocked and "rocketry" in unlocked) or ("L1_mirror_hub" in solar_system.colonies and t_lvl >= 1.55)
        has_elevator = "space_elev" in unlocked
        has_orbital_ring = "smart_matter" in unlocked and ("space_elev" in unlocked or "dyson" in unlocked)

        # Anchor orbital demand (satellites, orbital compute, colony resupply, tourism)
        offworld_pop = sum(c.population for c in solar_system.colonies.values())
        base_demand_tons = (
            180.0
            + (population / 1.0e6) * 420.0 * max(0.4, real_wage) * (1.0 + 0.9 * t_lvl)
            + offworld_pop * 1.35
            + self.compute_heat.orbital_compute_gw * 1_800.0
        )

        # Reusability-Traffic-Turnaround Flywheel
        mfg_musd = self._p("booster_manufacturing_cost_musd", 60.0)
        refurb_musd = self._p("booster_refurbishment_cost_musd", 3.0)
        pen_musd = self._p("reusable_payload_penalty_opportunity_musd", 5.0)
        tower_mult = self._p("tower_catch_turnaround_multiplier", 1.45)

        tower_active = has_computers and has_materials and base_demand_tons >= 2_500.0
        self.launch.tower_catch_active = tower_active

        flights_life = 1.0
        if has_computers:
            flights_life = min(120.0, 12.0 + 18.0 * t_lvl + (28.0 if tower_active else 0.0))
        self.launch.flights_per_booster_life = flights_life
        self.launch.turnaround_days = max(0.35, (48.0 / max(1.0, math.sqrt(flights_life))) / (tower_mult if tower_active else 1.0))
        self.launch.single_pad_concentration_risk = 0.24 if (tower_active and base_demand_tons < 25_000.0) else 0.07

        payload_tons = 45.0 * (1.32 if tower_active else 1.0) * (1.0 + 0.25 * t_lvl)
        eff_refurb = refurb_musd / (1.35 if tower_active else 1.0)
        eff_pen = pen_musd * (0.55 if tower_active else 1.0)
        fixed_pad_musd_yr = 140.0
        est_flights = max(4.0, base_demand_tons / payload_tons)
        cost_per_flight_musd = (mfg_musd / flights_life) + eff_refurb + eff_pen + (fixed_pad_musd_yr / est_flights)
        rocket_cost_usd_ton = max(145_000.0, (cost_per_flight_musd * 1.0e6) / payload_tons)

        # Evaluate Fixed-Infrastructure Megastructure Break-Even via SciPy brentq
        # Annualized megastructure cost/ton(Q) = Capex_ann / Q + Energy_cost_per_ton
        # 62.5 MJ/kg = 17,361 kWh/ton -> ~$3,500-$10,000/ton operational floor
        escape_mj_kg = self._p("ideal_earth_escape_specific_energy_mj_per_kg", 62.5)
        elec_usd_per_mj = 0.14 / (1.0 + 0.35 * t_lvl + (0.6 if "fusion" in unlocked else 0.0))
        op_floor_usd_ton = max(2_800.0, escape_mj_kg * 1000.0 * elec_usd_per_mj * 1.8)
        # Bounded endogenous discount rate (1.5%-28%) scales annualized capital hurdle (CRF = r + dep)
        r_disc = float(np.clip(endogenous_discount_rate, 0.015, 0.28))
        self.endogenous_discount_rate = r_disc
        crf_mult = (r_disc + 0.035) / 0.085
        annualized_capex_usd = (4.2e10 if has_orbital_ring else (2.4e10 if has_elevator else 9.5e9)) * crf_mult

        def _cost_diff(q_tons: float) -> float:
            return (annualized_capex_usd / max(1.0, q_tons)) + op_floor_usd_ton - rocket_cost_usd_ton

        try:
            if _cost_diff(1.0e3) * _cost_diff(5.0e8) < 0:
                breakeven_q = float(brentq(_cost_diff, 1.0e3, 5.0e8, xtol=10.0))
            else:
                breakeven_q = float(annualized_capex_usd / max(1.0, rocket_cost_usd_ton - op_floor_usd_ton))
        except Exception:
            breakeven_q = self._p("megastructure_amortization_throughput_tons_yr", 250_000.0)

        self.launch.megastructure_breakeven_tons_yr = max(15_000.0, breakeven_q)

        # Demand elasticity feedback: cheaper launch multiplies orbital demand!
        megastruct_built = has_orbital_ring or has_elevator or has_skyhook
        self.launch.megastructure_amortized = bool(megastruct_built and base_demand_tons * 4.5 >= self.launch.megastructure_breakeven_tons_yr)

        if has_orbital_ring and self.launch.megastructure_amortized:
            shadow_cost = max(4_500.0, op_floor_usd_ton * 1.15)
            dom_mode = "orbital_ring_dual_stack"
        elif has_elevator and self.launch.megastructure_amortized:
            shadow_cost = max(12_000.0, op_floor_usd_ton * 2.1 + annualized_capex_usd / max(base_demand_tons * 8.0, breakeven_q))
            dom_mode = "space_elevator_dual_stack"
        elif has_skyhook:
            shadow_cost = min(rocket_cost_usd_ton * 0.52, 85_000.0)
            dom_mode = "skyhook_rotovator_hybrid"
        elif tower_active:
            shadow_cost = min(rocket_cost_usd_ton, 340_000.0)
            dom_mode = "tower_catch_superheavy"
        elif flights_life > 3.0:
            shadow_cost = min(self._p("benchmark_heavy_lift_launch_cost_usd_per_ton", 2_000_000.0), rocket_cost_usd_ton)
            dom_mode = "reusable_booster_fleet"
        else:
            shadow_cost = 5_200_000.0
            dom_mode = "expendable_heavy_lift"

        elasticity_mult = (2_000_000.0 / max(5_000.0, shadow_cost)) ** 0.42
        self.launch.shadow_launch_cost_usd_per_ton = float(shadow_cost)
        self.launch.annual_earth_launch_tons = float(base_demand_tons * elasticity_mult)
        self.launch.dominant_mode = dom_mode

        # Lunar / low-g electromagnetic mass-driver lift cost (1.6-2.4 km/s well, ~90%+ fuel cut)
        lunar_dv = self._p("dv_lunar_surface_to_orbit_kms", 1.6)
        lunar_r = tsiolkovsky_mass_ratio(lunar_dv, self._p("isp_chemical_hydrolox_sec", 450.0))
        if has_mass_driver:
            self.launch.lunar_lift_cost_usd_per_ton = max(1_800.0, 28_000.0 / (1.0 + 0.5 * t_lvl))
        else:
            self.launch.lunar_lift_cost_usd_per_ton = max(45_000.0, shadow_cost * ((lunar_r - 1.0) / 7.5))

        # Dual Space Architecture Modal Shares (rockets never drop to zero!)
        exp_share = self._p("deep_space_expendable_probe_share", 0.14) * (0.45 if megastruct_built else 1.0)
        rocket_floor = self._p("dual_space_architecture_rocket_floor_share", 0.18)
        modes_active = ["expendable_probe"]
        shares = {k: 0.0 for k in self.launch.modal_shares}
        shares["expendable_probe"] = exp_share
        rem = 1.0 - exp_share

        if megastruct_built and self.launch.megastructure_amortized:
            modes_active.extend(["tower_catch_heavy", "space_elevator_ring" if (has_elevator or has_orbital_ring) else "skyhook_rotovator"])
            shares["tower_catch_heavy"] = rocket_floor
            rem -= rocket_floor
            if has_mass_driver:
                modes_active.append("lunar_mass_driver")
                shares["lunar_mass_driver"] = rem * 0.24
                rem *= 0.76
            if has_elevator or has_orbital_ring:
                shares["space_elevator_ring"] = rem
            else:
                shares["skyhook_rotovator"] = rem
        else:
            if has_mass_driver:
                modes_active.append("lunar_mass_driver")
                shares["lunar_mass_driver"] = rem * 0.28
                rem *= 0.72
            if tower_active:
                modes_active.append("tower_catch_heavy")
                shares["tower_catch_heavy"] = rem * 0.75
                shares["reusable_booster"] = rem * 0.25
            elif flights_life > 2.0:
                modes_active.append("reusable_booster")
                shares["reusable_booster"] = rem
            else:
                shares["expendable_probe"] = 1.0

        self.launch.active_modes = modes_active
        self.launch.modal_shares = shares

        if self.launch.megastructure_amortized and "dual_space_architecture" not in self._logged_milestones:
            self._logged_milestones.add("dual_space_architecture")
            cite = self._retrieve_corpus_precedent("science_cosmos_paradigms")
            events.append({
                "type": "space_economy",
                "severity": "major",
                "causes": ["technological_research", "dual_use_megastructure"],
                "msg": (
                    f"Dual Space Architecture Amortized: Fixed launch megastructure ({dom_mode.replace('_', ' ')}) "
                    f"crossed {self.launch.megastructure_breakeven_tons_yr:,.0f} t/yr break-even, collapsing launch shadow price "
                    f"to ${shadow_cost:,.0f}/t while retaining {rocket_floor*100:.0f}% rapid reusable rocket sorties "
                    f"[Corpus: {cite['source_file']}]."
                ),
            })
        return events

    # -------------------------------------------------------------------------
    # 2. K-Factor Propellant Arbitrage & Stoichiometric Volatile Symbiosis
    # -------------------------------------------------------------------------

    def step_k_factor_and_volatile_symbiosis(
        self,
        dt: float,
        tech: Any,
        solar_system: Any,
        celss: Any,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if self.launch.dominant_mode == "pre_orbital":
            self.cislunar_k_factor = 2.40
            self.fuel_arbitrage_active = False
            return events

        # Compute off-world ISRU propellant + vitamin-import unit cost vs Qamar launch shadow price
        vitamin_frac = self._p("earth_high_complexity_import_mass_fraction", 0.03) / (1.0 + 0.25 * tech.total_tech_level)
        total_isru_prop_tons = sum(dep.propellant_lh2_lox_tons for dep in celss.depots.values()) if celss else 0.0
        isru_scale_factor = 1.0 / (0.35 + math.log10(max(10.0, total_isru_prop_tons + solar_system.annual_volatiles_mined_tons)))

        delivered_isru_cost = (
            self.launch.lunar_lift_cost_usd_per_ton * (1.0 + 1.4 * isru_scale_factor)
            + vitamin_frac * self.launch.shadow_launch_cost_usd_per_ton
        )
        earth_cost = max(1_000.0, self.launch.shadow_launch_cost_usd_per_ton)
        self.cislunar_k_factor = float(np.clip(delivered_isru_cost / earth_cost, 0.06, 3.50))
        self.fuel_arbitrage_active = bool(
            self.cislunar_k_factor < self._p("cislunar_k_factor_crossover", 1.0)
            and (len(solar_system.colonies) > 0 or solar_system.annual_volatiles_mined_tons > 0)
        )

        # Space-Elevator Paradox: ultra-cheap Earth launch narrows lunar fuel shield
        self.megastructure_isru_erosion = float(
            np.clip(1.0 - (earth_cost / 120_000.0), 0.0, 0.85)
        ) if self.launch.megastructure_amortized else 0.0

        self.earth_vitamin_imports_tons_yr = float(
            (sum(c.population for c in solar_system.colonies.values()) * 0.08 + total_isru_prop_tons * 0.01) * vitamin_frac
        )

        # Stoichiometric Regolith O2 Byproduct + Outer-System Ammonia -> Buffer N2 + H2O Symbiosis
        # 2 NH3 + 1.5 O2 -> N2 + 3 H2O (0.822 t N2 and 1.588 t H2O per ton NH3 oxidized)
        o2_byproduct_ratio = self._p("regolith_smelting_oxygen_byproduct_fraction", 0.42)
        n2_yield_ratio = self._p("ammonia_oxidation_n2_yield_ratio", 0.822)

        smelted_metals_yr = solar_system.annual_metals_mined_tons + sum(
            dep.annual_metal_yield_tons for dep in (celss.depots.values() if celss else ())
        )
        self.regolith_o2_byproduct_tons_yr = float(smelted_metals_yr * o2_byproduct_ratio)

        # Ammonia sourced from C-type carbonaceous asteroids and outer cryo-moons (Titan / Enceladus)
        outer_ammonia_sources = sum(
            col.population * 0.45 * solar_system.bodies[bid].volatile_richness
            for bid, col in solar_system.colonies.items()
            if bid in ("jovian_titan", "helios_ice_moon", "belt_transfer_hub")
        )
        self.ammonia_imported_tons_yr = float(0.18 * solar_system.annual_volatiles_mined_tons + outer_ammonia_sources)

        # Stoichiometric reaction limited by available NH3 and regolith byproduct O2 (1.41 t O2 per 1.0 t NH3)
        reactable_nh3_yr = min(self.ammonia_imported_tons_yr, self.regolith_o2_byproduct_tons_yr / 1.41)
        self.synthesized_buffer_n2_tons_yr = float(reactable_nh3_yr * n2_yield_ratio)
        self.synthesized_water_tons_yr = float(reactable_nh3_yr * 1.588)

        # Inject synthesized N2 buffer & H2O through CELSS conservation ledger (W-03 unification)
        if celss and celss.habitats and (self.synthesized_buffer_n2_tons_yr > 0 or self.synthesized_water_tons_yr > 0):
            n_habs = len(celss.habitats)
            n2_kg_per_hab = (self.synthesized_buffer_n2_tons_yr * 1000.0 * dt) / n_habs
            h2o_kg_per_hab = (self.synthesized_water_tons_yr * 1000.0 * dt) / n_habs
            if hasattr(celss, "inject_external_volatiles"):
                celss.inject_external_volatiles(n2_kg_per_hab, h2o_kg_per_hab)
            else:
                for hab in celss.habitats.values():
                    max_n2_add = max(0.0, hab.population_supported * 560.0 - hab.buffer_n2_kg)
                    actual_n2 = min(n2_kg_per_hab, max_n2_add)
                    actual_h2o = min(h2o_kg_per_hab, hab.population_supported * 400.0)
                    hab.buffer_n2_kg += actual_n2
                    hab.h2o_kg += actual_h2o
                    hab.cumulative_import_input_kg += (actual_n2 + actual_h2o)

        # Boost orbital depot dv_discount_factor when K-factor arbitrage is profitable
        if celss and self.fuel_arbitrage_active:
            arb_bonus = float(np.clip((1.0 - self.cislunar_k_factor) * 0.14, 0.0, 0.12))
            for dep in celss.depots.values():
                dep.dv_discount_factor = float(np.clip(dep.dv_discount_factor + arb_bonus * 0.25, 0.05, 0.44))

        if self.fuel_arbitrage_active and "k_factor_arbitrage" not in self._logged_milestones:
            self._logged_milestones.add("k_factor_arbitrage")
            cite = self._retrieve_corpus_precedent("political_economy_inequality")
            events.append({
                "type": "space_economy",
                "severity": "major",
                "causes": ["orbital_transfer_window", "technological_research"],
                "msg": (
                    f"Cis-Lunar Propellant Arbitrage Crossover (K-Factor = {self.cislunar_k_factor:.2f} < 1.0): "
                    f"Orbital tugs switched from Qamar-launched fuel to local ISRU LOX/LH2 & regolith O2 depots "
                    f"('Sell Propellant First' flywheel active) [Corpus: {cite['source_file']}]."
                ),
            })
        return events

    # -------------------------------------------------------------------------
    # 3. Energy–Compute–Waste-Heat Coupling & Loss-Leader / Market-Glut Dynamics
    # -------------------------------------------------------------------------

    def step_compute_heat_and_mining_gluts(
        self,
        dt: float,
        population: float,
        tech: Any,
        solar_system: Any,
        celss: Any = None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        unlocked: set[str] = set(tech.unlocked)
        t_lvl = float(tech.total_tech_level)

        if self.launch.dominant_mode == "pre_orbital" or "computers" not in unlocked:
            self.compute_heat = OrbitalComputeAndHeatState()
        else:
            # 24/7 Orbital Solar + Co-Located AI Compute Farms bounded by Vacuum Radiator Capacity
            rad_kw_m2 = self._p("radiator_heat_rejection_kw_per_m2", 0.42) * (1.35 if "nanotech" in unlocked else 1.0)
            l1_active = "L1_mirror_hub" in solar_system.colonies or "low_orbit_ring" in solar_system.colonies
            lunar_silicon_mult = 1.65 if "cislunar_depot" in solar_system.colonies else 1.0

            solar_gw = (
                (0.25 + 1.8 * t_lvl + (4.5 if "ai" in unlocked else 0.0) + (18.0 if "dyson" in unlocked else 0.0))
                * lunar_silicon_mult
                * (1.8 if l1_active else 1.0)
                * ((2_000_000.0 / max(8_000.0, self.launch.shadow_launch_cost_usd_per_ton)) ** 0.28)
            )
            # Radiator area scales with structural materials & lunar aluminum/glass smelting
            rad_area_km2 = (0.45 + 2.4 * t_lvl + solar_system.annual_metals_mined_tons / 1.8e5) * lunar_silicon_mult
            rad_cap_mw = rad_area_km2 * 1.0e6 * rad_kw_m2 * 1e-3  # km^2 -> m^2 * kW/m^2 -> MW

            # Hard thermodynamic ceiling: compute thermal load cannot exceed radiator infrared rejection!
            desired_compute_mw = solar_gw * 1000.0 * (0.72 if "ai" in unlocked else 0.38)
            actual_compute_mw = min(desired_compute_mw, rad_cap_mw * 0.98)

            planet_grid_mw = max(100.0, (population / 1.0e6) * 950.0 * (1.0 + 0.6 * t_lvl))
            dc_demand_mw = planet_grid_mw * self._p("terrestrial_datacenter_grid_share", 0.045) * (2.2 if "ai" in unlocked else 1.0)
            offload_share = float(np.clip(actual_compute_mw / max(10.0, dc_demand_mw + actual_compute_mw), 0.0, 0.92))

            self.compute_heat = OrbitalComputeAndHeatState(
                orbital_solar_gw=solar_gw,
                orbital_compute_gw=actual_compute_mw / 1000.0,
                radiator_area_km2=rad_area_km2,
                radiator_capacity_mw=rad_cap_mw,
                compute_thermal_load_mw=actual_compute_mw,
                heat_utilization_ratio=actual_compute_mw / max(1.0, rad_cap_mw),
                terrestrial_grid_offload_share=offload_share,
                zero_g_semiconductor_bonus=float(np.clip(0.04 + 0.14 * offload_share * lunar_silicon_mult, 0.0, 0.25)),
            )

            if self.compute_heat.orbital_compute_gw >= 1.0 and "orbital_cloud_keystone" not in self._logged_milestones:
                self._logged_milestones.add("orbital_cloud_keystone")
                cite = self._retrieve_corpus_precedent("critical_surveillance_tech")
                events.append({
                    "type": "space_economy",
                    "severity": "major",
                    "causes": ["technological_research", "surveillance_automation"],
                    "msg": (
                        f"Orbital AI Cloud Keystone ({self.compute_heat.orbital_compute_gw:.2f} GW): "
                        f"Co-located 24/7 solar-compute arrays offloaded {offload_share*100:.0f}% of planetary data-center "
                        f"power & cooling demand onto vacuum radiator fins [Corpus: {cite['source_file']}]."
                    ),
                })

        # Precious-Metal Loss-Leader vs Market-Glut Compression & Industrial Steel Pivot
        spot_0 = self._p("nea_gold_spot_price_musd_per_ton", 124.0)
        glut_scale = self._p("precious_metal_glut_scale_tons_yr", 450.0)
        depot_metals_yr = sum(
            dep.annual_metal_yield_tons for dep in (celss.depots.values() if celss else ())
        )
        depot_vols_yr = sum(
            dep.annual_propellant_yield_tons + dep.annual_volatile_yield_tons
            for dep in (celss.depots.values() if celss else ())
        )
        total_offworld_metals_yr = float(solar_system.annual_metals_mined_tons + depot_metals_yr)
        cum_metals = float(getattr(solar_system, "cumulative_metals_mined_tons", 0.0))
        # Durable PGM stock + annual M-type pod deliveries permanently compress precious-metal spot prices
        pgm_effective_tons = total_offworld_metals_yr * 0.0035 + cum_metals * 0.00005
        self.precious_metal_glut_index = float(np.clip(pgm_effective_tons / max(10.0, glut_scale + pgm_effective_tons), 0.0, 0.98))

        marginal_pod_cost_musd = max(4.5, 40.0 * (self.launch.shadow_launch_cost_usd_per_ton / 2_000_000.0) ** 0.35)
        self.precious_metal_spot_musd_per_ton = float(
            marginal_pod_cost_musd + (spot_0 - marginal_pod_cost_musd) / (1.0 + (pgm_effective_tons / glut_scale) ** 1.25)
        )
        # Discounted FOB departure price (~50% of spot due to multi-year transit lag & actuarial reentry risk)
        self.precious_metal_fob_musd_per_ton = float(
            max(marginal_pod_cost_musd * 0.95, self.precious_metal_spot_musd_per_ton * 0.50)
        )

        # In-space bulk structural steel approaches $10,000/t benchmark as orbital refining scales
        mature_steel = self._p("mature_in_space_bulk_steel_usd_per_ton", 10_000.0)
        metal_maturity = min(1.0, math.log1p((total_offworld_metals_yr + cum_metals * 0.02) / 12_000.0) / 4.0)
        self.in_space_steel_price_usd_per_ton = float(
            max(
                mature_steel * 0.85,
                min(self.launch.shadow_launch_cost_usd_per_ton * 1.15, mature_steel + (320_000.0 - mature_steel) * (1.0 - metal_maturity)),
            )
        )
        self.launch.annual_offworld_isru_tons = float(
            total_offworld_metals_yr + solar_system.annual_volatiles_mined_tons + depot_vols_yr
        )

        # Zero-G High-Value/Low-Mass Exports (ZBLAN fiber, ultra-pure chips, bio-printed organs)
        self.zero_g_high_value_exports_musd_yr = float(
            (sum(c.population for c in solar_system.colonies.values()) * 0.012 + self.compute_heat.orbital_compute_gw * 140.0)
            * (1.0 + 0.5 * t_lvl)
        )

        # Mining Boom-and-Bust Ghost Towns vs. Paraterraforming Real-Estate Conversion
        conv_rate = self._p("paraterraforming_conversion_rate", 0.035)
        for bid, col in solar_system.colonies.items():
            prev_pt = self.paraterraformed_real_estate_index.get(bid, 0.05)
            # High glut + pure corporate extraction risks ghost-town bust unless converted into dome/cavern real estate
            can_paraterraform = col.autonomy_stage in ("dependent_territory", "autonomous_commonwealth", "sovereign_world")
            if can_paraterraform:
                new_pt = min(1.0, prev_pt + conv_rate * (0.4 + col.infrastructure_level) * dt)
                ghost_risk = max(0.02, 0.25 * self.precious_metal_glut_index * (1.0 - new_pt))
                # Paraterraforming tunnels/slag actively boosts permanent colony habitat infrastructure!
                col.infrastructure_level = float(min(1.0, col.infrastructure_level + 0.004 * new_pt * dt))
            else:
                new_pt = min(1.0, prev_pt + 0.25 * conv_rate * dt)
                ghost_risk = float(np.clip(0.55 * self.precious_metal_glut_index * (1.0 - new_pt), 0.02, 0.75))
            self.paraterraformed_real_estate_index[bid] = round(new_pt, 3)
            self.ghost_town_risk_by_body[bid] = round(ghost_risk, 3)

        if self.precious_metal_glut_index >= 0.55 and "pgm_glut_steel_pivot" not in self._logged_milestones:
            self._logged_milestones.add("pgm_glut_steel_pivot")
            cite = self._retrieve_corpus_precedent("political_economy_inequality")
            events.append({
                "type": "space_economy",
                "severity": "minor",
                "causes": ["technological_research", "wealth_inequality_r_gt_g"],
                "msg": (
                    f"Precious-Metal Market Glut & Industrial Pivot: Routine asteroid pods compressed gold/PGM spot "
                    f"to ${self.precious_metal_spot_musd_per_ton:.1f}M/t; off-world miners pivoted to in-orbit bulk "
                    f"structural steel (${self.in_space_steel_price_usd_per_ton:,.0f}/t) & paraterraforming [Corpus: {cite['source_file']}]."
                ),
            })
        return events

    # -------------------------------------------------------------------------
    # 4. Multi-Tier Logistics NetworkX Graph & SciPy LP Flow Allocation
    # -------------------------------------------------------------------------

    def solve_multimodal_trade_flows(
        self,
        tech: Any,
        solar_system: Any,
        celss: Any,
    ) -> None:
        """
        Builds `self.supply_graph` (`networkx.DiGraph`) across active orbital junctions
        and uses `scipy.optimize.linprog` to allocate cargo across Fast-Priority,
        Aldrin-Cycler/SEP-Tug, and Slow-Ballistic/Megafreighter tiers.
        """
        self.supply_graph.clear()
        self.active_supply_flows = []
        if self.launch.dominant_mode == "pre_orbital":
            self.total_interhub_trade_tons_yr = 0.0
            return

        unlocked: set[str] = set(tech.unlocked)
        cycler_disc = self._p("cycler_and_megafreighter_fuel_saving_factor", 0.22)

        # Solve 3-tier modal split via SciPy linprog:
        # Minimize c^T x = [cost_fast, cost_cycler, cost_ballistic]
        # subject to:
        #   x0 + x1 + x2 == total_tonnage
        #   x0 >= urgent_rescue_and_chip_floor (12% of tonnage)
        #   x2 <= bulk_ice_steel_share_cap (68% of tonnage)
        total_tons = max(
            100.0,
            self.launch.annual_offworld_isru_tons + self.launch.annual_earth_launch_tons * 0.35,
        )
        c_vec = np.array([
            1.00,                                  # Fast chemical / NTR priority lane
            0.46 if "rocketry" in unlocked else 0.75,  # Standard SEP/NEP tug & Aldrin Cycler lane
            cycler_disc,                           # Slow weak-stability ballistic / megafreighter lane
        ], dtype=np.float64)

        A_eq = np.array([[1.0, 1.0, 1.0]], dtype=np.float64)
        b_eq = np.array([1.0], dtype=np.float64)
        has_cyclers = len(solar_system.colonies) >= 2 or "space_elev" in unlocked or "nuclear" in unlocked
        bounds = [
            (0.12, 1.0),
            (0.15 if has_cyclers else 0.05, 0.75),
            (0.0, 0.65 if self.launch.annual_offworld_isru_tons > 500.0 else 0.25),
        ]
        res = linprog(c_vec, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
        if res.success and res.x is not None:
            s_fast, s_cyc, s_bal = float(res.x[0]), float(res.x[1]), float(res.x[2])
        else:
            s_fast, s_cyc, s_bal = 0.20, 0.35, 0.45

        self.tier_tonnage_shares = {
            "fast_crew_priority": round(s_fast, 3),
            "standard_tug_cycler": round(s_cyc, 3),
            "slow_bulk_ballistic": round(s_bal, 3),
        }

        # Populate NetworkX inter-hub supply graph
        self.supply_graph.add_node("homeworld", name="Qamar", role="metropole_vitamin_exporter")
        for bid, col in solar_system.colonies.items():
            body = solar_system.bodies[bid]
            role = (
                "propellant_and_slag_quarry" if bid == "cislunar_depot"
                else ("lagrange_interchange_depot" if body.body_class in ("lagrange_hub", "orbital_hub")
                      else ("auric_industrial_twin" if bid == "thurayya" else "deep_space_isru_colony"))
            )
            self.supply_graph.add_node(bid, name=body.name, role=role, pop=round(col.population, 0))

            tw = solar_system.homeworld_transfers.get(bid)
            dv = tw.effective_dv_kms if tw else 8.0

            # Outbound high-complexity vitamin & crew priority lane
            vit_tons = max(15.0, col.population * 0.025)
            self.supply_graph.add_edge(
                "homeworld", bid,
                commodity="chips_catalysts_crew",
                tier="fast_crew_priority",
                dv_kms=round(dv, 2),
                annual_tons=round(vit_tons, 1),
            )
            self.active_supply_flows.append({
                "origin": "Qamar",
                "dest": body.name,
                "commodity": "Precision Chips & Crew",
                "tier": "fast_crew_priority",
                "annual_tons": round(vit_tons, 1),
            })

            # Inbound propellant arbitrage / bulk orbital steel / volatile ammonia lanes
            dep = celss.depots.get(bid) if celss else None
            export_tons = (
                (dep.annual_propellant_yield_tons + dep.annual_metal_yield_tons) * 8.0
                if dep else max(80.0, col.population * 0.45)
            )
            dest_hub = "L1_mirror_hub" if ("L1_mirror_hub" in solar_system.colonies and bid != "L1_mirror_hub") else "homeworld"
            dest_name = solar_system.bodies[dest_hub].name if dest_hub in solar_system.bodies else "Qamar"
            tier_used = "slow_bulk_ballistic" if body.heliocentric_r_au > 1.8 else "standard_tug_cycler"
            comm = "LOX/LH2 Propellant & Regolith Shielding" if bid == "cislunar_depot" else (
                "Ammonia & Cryo-Volatiles" if body.volatile_richness > 0.75 else "Bulk Orbital Steel & Alloys"
            )
            self.supply_graph.add_edge(
                bid, dest_hub,
                commodity=comm,
                tier=tier_used,
                dv_kms=round(max(0.25, dv - 3.5), 2),
                annual_tons=round(export_tons, 1),
            )
            self.active_supply_flows.append({
                "origin": body.name,
                "dest": dest_name,
                "commodity": comm,
                "tier": tier_used,
                "annual_tons": round(export_tons, 1),
            })

        self.total_interhub_trade_tons_yr = float(total_tons)

    # -------------------------------------------------------------------------
    # 5. Institutional Chokepoints, OpenFisca/CSP/SAT, & Post-Scarcity Markets
    # -------------------------------------------------------------------------

    def step_institutions_chokepoints_and_post_scarcity(
        self,
        dt: float,
        year: float,
        states: list[Any],
        sdt: Any,
        tech: Any,
        solar_system: Any,
        celss: Any,
        space_law: Any,
        ideology: Any,
        orgs_engine: Any,
        emergence: Any,
        economy_cpi: Any,
        kg: Any | None = None,
        one_world_gov_active: bool = False,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if self.launch.dominant_mode == "pre_orbital":
            return events

        # 1. Aggregate off-world jurisdictional weights for python-constraint OpenFisca schedule
        regimes = list(space_law.regimes.values()) if space_law and space_law.regimes else []
        if regimes:
            corp_sh = float(np.mean([r.jurisdiction_shares.get("corporate_concession", 0.25) for r in regimes]))
            comm_sh = float(np.mean([r.jurisdiction_shares.get("waqf_commons_trusteeship", 0.15) for r in regimes]))
            auto_sh = float(np.mean([r.jurisdiction_shares.get("plurinational_assembly", 0.15) for r in regimes]))
        else:
            corp_sh, comm_sh, auto_sh = 0.28, 0.22, 0.18

        max_celss_scarcity = max((h.scarcity_index for h in celss.habitats.values()), default=0.0) if celss else 0.0
        self.fiscal_statutes = solve_charter_tariff_csp(
            corp_share=corp_sh,
            commons_share=comm_sh,
            autonomy_share=auto_sh,
            high_scarcity=(max_celss_scarcity >= 0.42),
        )

        # Apply Genius-unlocked OpenFisca statutory enhancements
        unlocked_mechs = set(orgs_engine.unlocked_mechanisms) if orgs_engine else set()
        if "algorithmic_commons_dividend" in unlocked_mechs:
            self.fiscal_statutes["commons_dividend"] = round(min(0.30, self.fiscal_statutes["commons_dividend"] + 0.05), 3)
        if "non_usurious_waqf_credit" in unlocked_mechs:
            self.fiscal_statutes["port_tariff"] = round(max(0.02, self.fiscal_statutes["port_tariff"] - 0.02), 3)

        # 2. Chokepoint Monopoly & Company-Scrip / Autarky Hoarding Dynamics
        syndicate_cap, total_org_cap = 0.0, 1.0
        if orgs_engine and orgs_engine.organizations:
            for org in orgs_engine.organizations.values():
                if org.scale in ("orbital", "interplanetary"):
                    total_org_cap += float(org.capital)
                    if org.archetype in ("capitalist_syndicate", "imperial_hegemon"):
                        syndicate_cap += float(org.capital)
        syndicate_dom = syndicate_cap / total_org_cap

        raw_chokepoint = float(
            np.clip(
                0.12 + 0.52 * syndicate_dom + 0.28 * corp_sh - 0.35 * comm_sh - 0.18 * auto_sh,
                0.04,
                0.85,
            )
        )
        self.company_scrip_prevalence = float(
            np.clip((raw_chokepoint - 0.28) * 1.35 * (1.0 - comm_sh), 0.0, 0.80)
        ) if len(solar_system.colonies) > 0 else 0.0

        # Isolated colonies without open-port trade redundancy suffer hoarding & scrip inflation
        avg_tau = float(np.mean([solar_system.get_light_lag_to_home(b) for b in solar_system.colonies])) if solar_system.colonies else 0.0
        trade_redundancy = min(1.0, len(self.active_supply_flows) / 8.0)
        self.autarky_hoarding_index = float(
            np.clip(
                self._p("autarky_hoarding_inflation_gain", 0.45)
                * (0.45 * max_celss_scarcity + 0.35 * self.company_scrip_prevalence + 0.20 * min(1.0, avg_tau / 45.0))
                * (1.15 - 0.65 * trade_redundancy),
                0.0,
                1.0,
            )
        )

        # 3. Formal Z3 / SymPy SAT Constitutional & Thermodynamic Audit
        waqf_or_anti_enclosure = comm_sh >= 0.24
        if ideology:
            for inv_map in ideology.basic_structure_invariants.values():
                if "commons_vs_enclosure" in inv_map:
                    waqf_or_anti_enclosure = True
                    break

        min_prop = min((d.propellant_lh2_lox_tons for d in celss.depots.values()), default=0.0) if celss else 0.0
        md_active = "lunar_mass_driver" in self.launch.active_modes
        md_escrowed = True
        dual_treaties = getattr(space_law, "dual_use_treaties", {}) if space_law else {}
        if "mass_driver_accord" in dual_treaties:
            md_t = dual_treaties["mass_driver_accord"]
            md_escrowed = bool(md_t.kinetic_vector_interlock and md_t.multilateral_telemetry_escrow)

        ceiling = self._p("chokepoint_monopoly_rent_ceiling", 0.38)
        audit = verify_space_economy_invariants_sat(
            chokepoint_monopoly_index=raw_chokepoint,
            monopoly_ceiling=ceiling,
            company_scrip_active=(self.company_scrip_prevalence >= 0.22),
            waqf_or_commons_protected=waqf_or_anti_enclosure,
            compute_thermal_mw=self.compute_heat.compute_thermal_load_mw,
            radiator_capacity_mw=max(1.0, self.compute_heat.radiator_capacity_mw),
            min_depot_propellant_tons=min_prop,
            mass_driver_active=md_active,
            mass_driver_escrowed=md_escrowed,
        )
        self.last_sat_audit = audit

        # Two Natural Monopoly / Chokepoint Regimes:
        # Situation 1 (Unregulated): First-degree price discrimination by private operators
        # Situation 2 (Regulated / One-World Government): Planetary/Interplanetary state caps monopoly pricing
        if one_world_gov_active:
            self.chokepoint_regime = "one_world_regulated"
            self.chokepoint_monopoly_index = float(min(raw_chokepoint, 0.14))
            self.chokepoint_first_degree_surplus_capture = 0.04
            self.company_scrip_prevalence *= 0.15
        elif "chokepoint_or_scrip_enclosure_struck_down" in audit["violations"]:
            # Trust-busting remedy: enforce open-docking ring common-carrier charter & abolish scrip!
            self.chokepoint_regime = "common_carrier_remedy"
            self.chokepoint_monopoly_index = float(min(raw_chokepoint, ceiling * 0.78))
            self.chokepoint_first_degree_surplus_capture = float(0.25 * self.chokepoint_monopoly_index)
            self.company_scrip_prevalence *= 0.35
            self.trust_bust_count += 1
            if self.trust_bust_count == 1 or self.trust_bust_count % 12 == 0:
                cite = self._retrieve_corpus_precedent("constitutional_law")
                events.append({
                    "type": "space_economy",
                    "severity": "major",
                    "causes": ["judicial_review", "celss_scarcity"],
                    "msg": (
                        f"Anti-Chokepoint Common-Carrier Decree ({audit['solver_backend']}): "
                        f"Struck down company-scrip & life-support/docking monopoly (rent {raw_chokepoint:.2f} > {ceiling:.2f}), "
                        f"mandating universal hose-and-hatch open depot access [Corpus: {cite['source_file']}]."
                    ),
                })
        else:
            self.chokepoint_regime = "unregulated_first_degree_pd"
            self.chokepoint_monopoly_index = raw_chokepoint
            # Situation 1: Private operator extracts first-degree price-discriminated surplus
            self.chokepoint_first_degree_surplus_capture = float(np.clip(0.85 * raw_chokepoint, 0.05, 0.88))

        # 4. Post-Scarcity Scarcity Migration & Non-Material Black Markets
        cpi_abundance = max(0.0, (105.0 - float(economy_cpi.planet_cpi)) / 55.0) if economy_cpi else 0.0
        energy_abundance = min(1.0, math.log1p(self.compute_heat.orbital_solar_gw) / 3.2)
        launch_abundance = max(0.0, 1.0 - (self.launch.shadow_launch_cost_usd_per_ton / 250_000.0))
        self.post_scarcity_index = float(
            np.clip(
                0.35 * cpi_abundance + 0.35 * energy_abundance + 0.30 * launch_abundance,
                0.0,
                0.98,
            )
        )

        ps = self.post_scarcity_index
        pos_w = self._p("post_scarcity_positional_weight", 0.65)
        self.positional_scarcities = {
            "prime_orbital_slots": round(float(np.clip(0.08 + 0.85 * ps * pos_w + 0.15 * len(solar_system.colonies) / 8.0, 0.05, 1.0)), 3),
            "human_attention_and_time": round(float(np.clip(0.12 + 0.88 * ps, 0.05, 1.0)), 3),
            "verified_provenance_authorship": round(float(np.clip(0.10 + 0.82 * ps * (1.2 if "ai" in tech.unlocked else 0.7), 0.05, 1.0)), 3),
            "compute_latency_priority": round(float(np.clip(0.08 + 0.78 * self.compute_heat.heat_utilization_ratio * (0.4 + ps), 0.05, 1.0)), 3),
            "jurisdictional_legitimacy": round(float(np.clip(0.14 + 0.65 * ps + 0.25 * self.chokepoint_monopoly_index, 0.05, 1.0)), 3),
        }

        # Non-material & regulatory-arbitrage black markets grow with post-scarcity + orthodoxy/censorship friction
        avg_orthodoxy = 0.25
        if ideology and ideology.polity_factions:
            orth_vals = [
                max(0.0, -f.axes.get("orthodoxy_vs_syncretism", 0.0))
                for flist in ideology.polity_factions.values()
                for f in flist
            ]
            if orth_vals:
                avg_orthodoxy = float(np.mean(orth_vals))

        bm_elast = self._p("post_scarcity_black_market_elasticity", 0.52)
        self.post_scarcity_black_market_index = float(
            np.clip(
                bm_elast * (0.55 * ps * (0.35 + avg_orthodoxy) + 0.45 * self.chokepoint_monopoly_index * (0.3 + self.autarky_hoarding_index)),
                0.01,
                0.95,
            )
        )
        if ps >= 0.42:
            if "ai" in tech.unlocked and self.positional_scarcities["compute_latency_priority"] >= 0.45:
                self.dominant_black_market_sector = "unthrottled_shadow_ai_compute_enclaves"
            elif self.positional_scarcities["verified_provenance_authorship"] >= 0.48:
                self.dominant_black_market_sector = "human_provenance_and_heritage_arbitrage"
            else:
                self.dominant_black_market_sector = "subleased_geo_lagrange_orbital_slots"
        elif self.autarky_hoarding_index >= 0.22:
            self.dominant_black_market_sector = "off_ledger_oxygen_and_spare_parts_smuggling"
        else:
            self.dominant_black_market_sector = "minimal"

        if ps >= 0.50 and "post_scarcity_migration" not in self._logged_milestones:
            self._logged_milestones.add("post_scarcity_migration")
            cite = self._retrieve_corpus_precedent("general_intellectual")
            events.append({
                "type": "space_economy",
                "severity": "major",
                "causes": ["technological_research", "ip_commons_regime"],
                "msg": (
                    f"Post-Scarcity Value Migration (Index {ps:.2f}): Bulk energy & orbital steel reached near-zero "
                    f"marginal cost; commerce & shadow markets ({self.dominant_black_market_sector.replace('_', ' ')}) "
                    f"migrated to GEO/L1 slots, human attention, provenance, and latency [Corpus: {cite['source_file']}]."
                ),
            })

        # 5. Export canonical price wedges for MacroEconomyEngine (E-01) instead of transiently overwriting economy_cpi.basket
        arb_relief = 0.88 if self.fuel_arbitrage_active else 1.0
        hoard_infl = 1.0 + 0.24 * self.autarky_hoarding_index + 0.14 * max(0.0, self.chokepoint_monopoly_index - 0.25)
        self.price_wedges = {
            "transport_mult": round(float(arb_relief * hoard_infl), 4),
            "materials_mult": round(float(0.90 if self.in_space_steel_price_usd_per_ton < 35_000 else 1.0), 4),
        }
        if economy_cpi is not None:
            for t_key in ("transit", "transport"):
                if t_key in economy_cpi.basket:
                    economy_cpi.basket[t_key] = round(max(38.0, economy_cpi.basket[t_key] * self.price_wedges["transport_mult"]), 1)
            for m_key in ("materials", "furnishings_maint"):
                if m_key in economy_cpi.basket:
                    economy_cpi.basket[m_key] = round(max(38.0, economy_cpi.basket[m_key] * self.price_wedges["materials_mult"]), 1)

        # Zero-G semiconductors & orbital AI compute accelerate CombinatorialTechEngine research
        if self.compute_heat.zero_g_semiconductor_bonus > 0.01:
            tech.accumulated_points += (4.0 + 38.0 * self.compute_heat.zero_g_semiconductor_bonus) * dt

        # Universal Commons Dividend & Orbital Grid Offload gently bolster Real Wages W
        dividend_boost = 0.004 * self.fiscal_statutes["commons_dividend"] * (0.4 + ps) * dt
        sdt.W = float(min(2.90, sdt.W + dividend_boost))

        # EmergenceEngine sector coupling: TradeLogistics & EnergyGrid benefit from K-factor depots & orbital solar
        if emergence is not None and hasattr(emergence, "sector_health"):
            if "global:TradeLogistics" in emergence.sector_health and self.fuel_arbitrage_active:
                emergence.sector_health["global:TradeLogistics"] = float(
                    min(1.0, emergence.sector_health["global:TradeLogistics"] + 0.015 * dt)
                )
            if "global:EnergyGrid" in emergence.sector_health and self.compute_heat.terrestrial_grid_offload_share > 0.1:
                emergence.sector_health["global:EnergyGrid"] = float(
                    min(1.0, emergence.sector_health["global:EnergyGrid"] + 0.015 * dt)
                )

        # Record RDF Knowledge Graph triples on milestone transitions
        if kg is not None and events:
            try:
                from engine.knowledge_graph import SIM
            except ImportError:
                from planet_sim.engine.knowledge_graph import SIM
            se_uri = SIM["SpaceEconomyNetwork"]
            kg.graph.add((se_uri, RDF.type, SIM.InterplanetaryEconomy))
            kg.graph.add((se_uri, RDFS.label, Literal(f"LaunchMode:{self.launch.dominant_mode} K={self.cislunar_k_factor:.2f}")))

        # Periodic history snapshot
        if (year - self._last_hist_year) >= 2.0 or not self.history:
            self._last_hist_year = year
            self.history.append({
                "year": round(year, 1),
                "launch_cost_usd_ton": round(self.launch.shadow_launch_cost_usd_per_ton, 0),
                "k_factor": round(self.cislunar_k_factor, 3),
                "orbital_compute_gw": round(self.compute_heat.orbital_compute_gw, 3),
                "in_space_steel_usd_ton": round(self.in_space_steel_price_usd_per_ton, 0),
                "chokepoint_index": round(self.chokepoint_monopoly_index, 3),
                "post_scarcity_index": round(self.post_scarcity_index, 3),
            })
            if len(self.history) > 90:
                self.history.pop(0)

        return events

    # -------------------------------------------------------------------------
    # Master Tick Entrypoint & Telemetry Serialization
    # -------------------------------------------------------------------------

    def step(
        self,
        dt: float,
        year: float,
        states: list[Any],
        atmosphere: Any,
        sdt: Any,
        tech: Any,
        solar_system: Any,
        celss: Any,
        spacers: Any,
        space_law: Any,
        ideology: Any,
        orgs_engine: Any,
        emergence: Any,
        economy_cpi: Any,
        kg: Any | None = None,
        endogenous_discount_rate: float = 0.05,
        one_world_gov_active: bool = False,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if dt <= 0:
            return events

        events.extend(self.step_launch_flywheel_and_megastructures(
            sdt.N, sdt.W, tech, solar_system, endogenous_discount_rate=endogenous_discount_rate
        ))
        events.extend(self.step_k_factor_and_volatile_symbiosis(dt, tech, solar_system, celss))
        events.extend(self.step_compute_heat_and_mining_gluts(dt, sdt.N, tech, solar_system, celss=celss))
        self.solve_multimodal_trade_flows(tech, solar_system, celss)
        events.extend(
            self.step_institutions_chokepoints_and_post_scarcity(
                dt, year, states, sdt, tech, solar_system, celss,
                space_law, ideology, orgs_engine, emergence, economy_cpi,
                kg=kg, one_world_gov_active=one_world_gov_active,
            )
        )
        return events

    def summary_dict(self) -> dict[str, Any]:
        return {
            "spec_parameter_count": len(self.spec),
            "corpus_run_tag": self.corpus_prior.active_run_tag if self.corpus_prior else ISAAC_ARTHUR_RUN_TAG,
            "launch_architecture": self.launch.to_dict(),
            "cislunar_k_factor": round(self.cislunar_k_factor, 3),
            "fuel_arbitrage_active": self.fuel_arbitrage_active,
            "megastructure_isru_erosion": round(self.megastructure_isru_erosion, 3),
            "volatile_symbiosis": {
                "regolith_o2_byproduct_tons_yr": round(self.regolith_o2_byproduct_tons_yr, 1),
                "ammonia_imported_tons_yr": round(self.ammonia_imported_tons_yr, 1),
                "synthesized_buffer_n2_tons_yr": round(self.synthesized_buffer_n2_tons_yr, 1),
                "synthesized_water_tons_yr": round(self.synthesized_water_tons_yr, 1),
                "earth_vitamin_imports_tons_yr": round(self.earth_vitamin_imports_tons_yr, 2),
            },
            "orbital_compute_and_heat": self.compute_heat.to_dict(),
            "markets_and_gluts": {
                "precious_metal_spot_musd_per_ton": round(self.precious_metal_spot_musd_per_ton, 2),
                "precious_metal_fob_musd_per_ton": round(self.precious_metal_fob_musd_per_ton, 2),
                "precious_metal_glut_index": round(self.precious_metal_glut_index, 3),
                "in_space_steel_price_usd_per_ton": round(self.in_space_steel_price_usd_per_ton, 0),
                "zero_g_high_value_exports_musd_yr": round(self.zero_g_high_value_exports_musd_yr, 2),
                "paraterraformed_real_estate": dict(self.paraterraformed_real_estate_index),
                "ghost_town_risk_by_body": dict(self.ghost_town_risk_by_body),
            },
            "multimodal_logistics": {
                "total_interhub_trade_tons_yr": round(self.total_interhub_trade_tons_yr, 1),
                "tier_tonnage_shares": dict(self.tier_tonnage_shares),
                "supply_graph_nodes": self.supply_graph.number_of_nodes(),
                "supply_graph_edges": self.supply_graph.number_of_edges(),
                "active_supply_flows": self.active_supply_flows[:12],
            },
            "institutions_and_post_scarcity": {
                "fiscal_statutes": dict(self.fiscal_statutes),
                "chokepoint_monopoly_index": round(self.chokepoint_monopoly_index, 3),
                "chokepoint_regime": self.chokepoint_regime,
                "chokepoint_first_degree_surplus_capture": round(self.chokepoint_first_degree_surplus_capture, 3),
                "endogenous_discount_rate_pct": round(self.endogenous_discount_rate * 100.0, 2),
                "company_scrip_prevalence": round(self.company_scrip_prevalence, 3),
                "autarky_hoarding_index": round(self.autarky_hoarding_index, 3),
                "trust_bust_count": self.trust_bust_count,
                "sat_audit": dict(self.last_sat_audit),
                "post_scarcity_index": round(self.post_scarcity_index, 3),
                "positional_scarcities": dict(self.positional_scarcities),
                "post_scarcity_black_market_index": round(self.post_scarcity_black_market_index, 3),
                "dominant_black_market_sector": self.dominant_black_market_sector,
            },
            "history": self.history[-50:],
        }
