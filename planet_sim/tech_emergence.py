"""
planet_sim/tech_emergence.py
Combinatorial Scientific Principle & Engineering Artifact Discovery DAG
(100% Torch-Free, Zero-LLM).

Replaces static linear tech progression with an endogenous `networkx.DiGraph` +
`rdflib` combinatorial innovation network driven by:
  1. Bipartite/multi-tier coupling of Scientific Principles (`kind='principle'`)
     and Engineering Artifacts (`kind='artifact'`), preserving 100% drop-in
     compatibility with all 26 canonical `TECH_TREE` IDs plus 8 off-world
     spacefaring/CELSS artifacts and 8 foundational scientific principles.
  2. Material & CELSS bottleneck-directed R&D reallocation (life-support O2/H2O
     deficits, radiation hazard, gravity-well Delta-v costs, EROI shortages,
     low-g physiological divergence, and planetary climate stress).
  3. Kuhnian Genius & School-of-Thought catalysis (`orgs_and_geniuses.py`).
  4. Inter-polity and inter-body diffusion over terrestrial + orbital trade graphs.
  5. OpenFisca / Z3-verified Intellectual Property vs. Open-Knowledge Commons
     regimes (patent enclosure boosting private syndicate R&D while throttling
     network spillover vs. open commons accelerating principle synthesis and
     cross-body diffusion).
"""

from __future__ import annotations

import re
from typing import Any

import numpy as np

try:
    from engine.repo_loader import init_refinement_repos
    from engine.technology import TECH_TREE as CANONICAL_TECH_TREE
    from tech_catalog_206 import build_catalog_206
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos
    from planet_sim.engine.technology import TECH_TREE as CANONICAL_TECH_TREE
    from planet_sim.tech_catalog_206 import build_catalog_206

init_refinement_repos()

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
        from sympy.logic.boolalg import And, Implies, Not
        from sympy.logic.inference import satisfiable
        _HAS_SYMPY_SAT = True
    except Exception:
        _HAS_SYMPY_SAT = False


# =============================================================================
# 1. Combinatorial Discovery Catalog (Principles + Canonical & Space Artifacts)
# =============================================================================

SCIENTIFIC_PRINCIPLES: dict[str, dict[str, Any]] = {
    "prin_thermodynamics": {
        "id": "prin_thermodynamics",
        "kind": "principle",
        "branch": "energy",
        "tier": 1,
        "prereqs": ["fire", "writing"],
        "cost": 320.0,
        "boost": 0.05,
        "bottleneck_tags": ["eroi_deficit", "climate_stress"],
        "display": "Statistical Thermodynamics",
        "desc": "Carnot efficiency bounds, entropy budgets, and phase-change heat engines.",
    },
    "prin_electromagnetism": {
        "id": "prin_electromagnetism",
        "kind": "principle",
        "branch": "energy",
        "tier": 2,
        "prereqs": ["combustion", "mathematics"],
        "cost": 1200.0,
        "boost": 0.07,
        "bottleneck_tags": ["eroi_deficit", "gravity_well_cost"],
        "display": "Maxwellian Electrodynamics",
        "desc": "Unified electromagnetic field equations enabling induction grids and telemetry.",
    },
    "prin_molecular_biology": {
        "id": "prin_molecular_biology",
        "kind": "principle",
        "branch": "bio",
        "tier": 2,
        "prereqs": ["medicine", "writing"],
        "cost": 1150.0,
        "boost": 0.06,
        "bottleneck_tags": ["celss_scarcity", "low_g_divergence"],
        "display": "Molecular & Cellular Biochemistry",
        "desc": "Enzymatic pathways, nucleic acid replication, and metabolic stoichiometry.",
    },
    "prin_cybernetics": {
        "id": "prin_cybernetics",
        "kind": "principle",
        "branch": "comp",
        "tier": 3,
        "prereqs": ["printing", "mathematics", "prin_electromagnetism"],
        "cost": 4800.0,
        "boost": 0.09,
        "bottleneck_tags": ["deep_space_lag", "volatile_propellant_need"],
        "display": "Cybernetic Control & Information Theory",
        "desc": "Shannon entropy, feedback stabilization, and autonomous control loops.",
    },
    "prin_quantum_nuclear": {
        "id": "prin_quantum_nuclear",
        "kind": "principle",
        "branch": "energy",
        "tier": 3,
        "prereqs": ["prin_thermodynamics", "prin_electromagnetism"],
        "cost": 5200.0,
        "boost": 0.10,
        "bottleneck_tags": ["eroi_deficit", "transit_dv_bottleneck"],
        "display": "Quantum & Relativistic Nuclear Physics",
        "desc": "Mass-energy equivalence, neutron cross-sections, and solid-state band theory.",
    },
    "prin_closed_ecology": {
        "id": "prin_closed_ecology",
        "kind": "principle",
        "branch": "bio",
        "tier": 3,
        "prereqs": ["genetics", "prin_molecular_biology", "prin_thermodynamics"],
        "cost": 6400.0,
        "boost": 0.10,
        "bottleneck_tags": ["celss_scarcity", "climate_stress"],
        "display": "Stoichiometric Closed-Loop Ecology",
        "desc": "Mass-conserving biogeochemical cycling for sealed habitats and biospheres.",
    },
    "prin_cryo_astrodynamics": {
        "id": "prin_cryo_astrodynamics",
        "kind": "principle",
        "branch": "space",
        "tier": 3,
        "prereqs": ["telescopes", "prin_thermodynamics", "mathematics"],
        "cost": 5800.0,
        "boost": 0.09,
        "bottleneck_tags": ["transit_dv_bottleneck", "volatile_propellant_need"],
        "display": "Cryogenic Fluid & Three-Body Astrodynamics",
        "desc": "Zero-boiloff cryogenics, Tsiolkovsky staging, and Lagrange manifold transfers.",
    },
    "prin_magnetohydrodynamics": {
        "id": "prin_magnetohydrodynamics",
        "kind": "principle",
        "branch": "space",
        "tier": 4,
        "prereqs": ["prin_quantum_nuclear", "rocketry"],
        "cost": 24000.0,
        "boost": 0.14,
        "bottleneck_tags": ["radiation_hazard", "deep_space_lag", "eroi_deficit"],
        "display": "Plasma Magnetohydrodynamics (MHD)",
        "desc": "High-beta plasma confinement, magnetic nozzles, and artificial magnetospheres.",
    },
}

SPACEFARING_ARTIFACTS: dict[str, dict[str, Any]] = {
    "closed_loop_celss": {
        "id": "closed_loop_celss",
        "kind": "artifact",
        "branch": "bio",
        "tier": 3,
        "prereqs": ["prin_closed_ecology", "biotech"],
        "cost": 13500.0,
        "boost": 0.18,
        "bottleneck_tags": ["celss_scarcity"],
        "display": "Bioregenerative Sabatier CELSS",
        "desc": "98%+ mass-closure algal/hydroponic and catalytic O2-H2O habitat life-support.",
    },
    "robotic_isru": {
        "id": "robotic_isru",
        "kind": "artifact",
        "branch": "space",
        "tier": 3,
        "prereqs": ["rocketry", "computers", "steel"],
        "cost": 14000.0,
        "boost": 0.18,
        "bottleneck_tags": ["volatile_propellant_need", "gravity_well_cost"],
        "display": "Robotic Cryo-ISRU Propellant Depots",
        "desc": "Autonomous regolith baking and water-ice electrolysis into orbital LH2/LOX.",
    },
    "beamed_power_array": {
        "id": "beamed_power_array",
        "kind": "artifact",
        "branch": "energy",
        "tier": 3,
        "prereqs": ["electricity", "rocketry", "prin_electromagnetism"],
        "cost": 15500.0,
        "boost": 0.16,
        "bottleneck_tags": ["eroi_deficit", "climate_stress"],
        "display": "L1 Phased-Array Microwave Power Beaming",
        "desc": "Lagrange orbital collector arrays beaming continuous exergy to off-world receivers.",
    },
    "nuclear_thermal_drive": {
        "id": "nuclear_thermal_drive",
        "kind": "artifact",
        "branch": "space",
        "tier": 4,
        "prereqs": ["nuclear", "rocketry", "prin_cryo_astrodynamics"],
        "cost": 22000.0,
        "boost": 0.20,
        "bottleneck_tags": ["transit_dv_bottleneck"],
        "display": "Bimodal Nuclear-Thermal Rocketry",
        "desc": "High-Isp hydrogen core propulsion halving interplanetary Hohmann transit durations.",
    },
    "low_g_bioadaptation": {
        "id": "low_g_bioadaptation",
        "kind": "artifact",
        "branch": "bio",
        "tier": 4,
        "prereqs": ["biotech", "prin_closed_ecology"],
        "cost": 26000.0,
        "boost": 0.16,
        "bottleneck_tags": ["low_g_divergence", "celss_scarcity"],
        "display": "Microgravity Osteo-Vascular Bio-Adaptation",
        "desc": "Epigenetic and mechanotransduction therapies stabilizing multi-generational Spacer physiology.",
    },
    "mag_shield": {
        "id": "mag_shield",
        "kind": "artifact",
        "branch": "mats",
        "tier": 4,
        "prereqs": ["prin_magnetohydrodynamics", "nanotech"],
        "cost": 32000.0,
        "boost": 0.18,
        "bottleneck_tags": ["radiation_hazard"],
        "display": "Superconducting Mini-Magnetospheres",
        "desc": "Active dipole radiation shielding protecting deep-space habitats and Jovian outposts.",
    },
    "orbital_mass_driver": {
        "id": "orbital_mass_driver",
        "kind": "artifact",
        "branch": "space",
        "tier": 4,
        "prereqs": ["robotic_isru", "prin_electromagnetism", "nanotech"],
        "cost": 38000.0,
        "boost": 0.22,
        "bottleneck_tags": ["gravity_well_cost", "volatile_propellant_need"],
        "display": "Electromagnetic Lunar/Belt Mass Drivers",
        "desc": "Reactionless linear induction catapults launching bulk ore and volatiles from low-g bodies.",
    },
    "fusion_torch_drive": {
        "id": "fusion_torch_drive",
        "kind": "artifact",
        "branch": "space",
        "tier": 5,
        "prereqs": ["fusion", "prin_magnetohydrodynamics", "nuclear_thermal_drive"],
        "cost": 95000.0,
        "boost": 0.34,
        "bottleneck_tags": ["deep_space_lag", "transit_dv_bottleneck"],
        "display": "D-He3 Brachistochrone Fusion Torch",
        "desc": "Continuous-acceleration magnetic nozzle fusion drives collapsing outer-system transit to weeks.",
    },
}

# Combinatorial cross-disciplinary principle prerequisites grafted onto canonical artifacts
_CANONICAL_COMBINATORIAL_EXTRAS: dict[str, tuple[list[str], list[str]]] = {
    "combustion": (["prin_thermodynamics"], ["eroi_deficit"]),
    "electricity": (["prin_electromagnetism"], ["eroi_deficit"]),
    "nuclear": (["prin_quantum_nuclear"], ["eroi_deficit"]),
    "fusion": (["prin_magnetohydrodynamics"], ["eroi_deficit", "deep_space_lag"]),
    "genetics": (["prin_molecular_biology"], ["celss_scarcity"]),
    "biotech": (["prin_molecular_biology"], ["celss_scarcity", "low_g_divergence"]),
    "eco_eng": (["prin_closed_ecology"], ["climate_stress", "celss_scarcity"]),
    "computers": (["prin_cybernetics"], ["deep_space_lag"]),
    "ai": (["prin_cybernetics"], ["deep_space_lag", "volatile_propellant_need"]),
    "steel": (["prin_thermodynamics"], ["gravity_well_cost"]),
    "nanotech": (["prin_quantum_nuclear"], ["radiation_hazard", "gravity_well_cost"]),
    "rocketry": (["prin_cryo_astrodynamics", "steel"], ["transit_dv_bottleneck"]),
    "space_elev": (["prin_cryo_astrodynamics"], ["gravity_well_cost"]),
    "dyson": (["beamed_power_array", "prin_magnetohydrodynamics"], ["eroi_deficit"]),
}


def build_combinatorial_catalog() -> dict[str, dict[str, Any]]:
    catalog: dict[str, dict[str, Any]] = {}
    for pid, pdata in SCIENTIFIC_PRINCIPLES.items():
        catalog[pid] = dict(pdata)

    for tid, tdata in CANONICAL_TECH_TREE.items():
        entry = dict(tdata)
        entry["kind"] = "artifact"
        extra_reqs, b_tags = _CANONICAL_COMBINATORIAL_EXTRAS.get(tid, ([], []))
        merged_reqs = list(dict.fromkeys(list(tdata["prereqs"]) + extra_reqs))
        entry["prereqs"] = merged_reqs
        entry["bottleneck_tags"] = list(b_tags)
        catalog[tid] = entry

    for aid, adata in SPACEFARING_ARTIFACTS.items():
        catalog[aid] = dict(adata)

    return catalog


# Batch 17: Single Source of Truth 206-Node Technology Tree (T0..T6) + Sagan Kardashev Float
COMBINATORIAL_CATALOG, NODE_DOCTRINE_FORKS, DISPLACEMENT_COEFF, DUAL_USE_RISK = build_catalog_206()

DOCTRINE_FORKS: tuple[str, ...] = (
    "balanced",
    "distributed_autonomy",
    "centralized_scale",
    "bio_regenerative",
)

TREE_RELATIONS: tuple[str, ...] = ("branch_chain", "principle_bridge")

KARDASHEV_P0_WATTS: float = 1.0e7        # K_0 = 0.10 pre-fire / early agricultural baseline
KARDASHEV_PHI_FLOOR: float = 0.18        # Structural floor preventing recessions collapsing K(t)

# Batch 18A: Off-world & megastructure habitat carrying capacities (K_{m,max})
# Keeps Qamar's own thermal ceiling at ~2.0T-2.2T while letting total civilization scale to 10^17+!
HABITAT_MEGASTRUCTURE_CAP: dict[str, float] = {
    "oneill_cylinders": 1.0e10,
    "asteroid_terraria": 5.0e11,
    "orbital_rings": 1.0e12,
    "birch_world_supports": 5.0e13,
    "dyson": 1.0e14,
    "ringworld_segments": 1.0e16,
    "alderson_strip_arrays": 1.0e17,
}


def classify_kardashev(k_val: float) -> tuple[str, str]:
    """Maps continuous Carl Sagan Kardashev float K(t) into disciplined K-0 / K-1 / K-2 age & sub-milestone."""
    k = float(k_val)
    if k < 0.45:
        return "Kardashev-0", "Pre-Industrial Thermal & Agrarian"
    if k < 0.70:
        return "Kardashev-0", "Industrial Grid & Electrification"
    if k < 0.85:
        return "Kardashev-0", "Global Information & Orbital"
    if k < 1.00:
        return "Kardashev-0", "High-Orbit Infrastructure Threshold"
    if k < 1.25:
        return "Kardashev-1", "Full Planetary Energy Budget"
    if k < 1.45:
        return "Kardashev-1", "Fusion & Cis-Lunar Economy"
    if k < 1.70:
        return "Kardashev-1", "Ecumenopolis & Orbital Rings"
    if k < 2.00:
        return "Kardashev-1", "Interplanetary Commonwealth"
    if k < 2.25:
        return "Kardashev-2", "Dyson Swarm (Solar Luminosity)"
    if k < 2.55:
        return "Kardashev-2", "Matrioshka & Stellar Lifting"
    return "Kardashev-2+", "Trans-Stellar Engineering"


def _doctrine_label(vec: list[float] | tuple[float, float]) -> str:
    """Maps 2D doctrine vector [autonomy, bio_regenerative] into a readable fork label."""
    if not vec or len(vec) < 2:
        return "balanced"
    aut, bio = float(vec[0]), float(vec[1])
    if bio >= 0.32 and bio >= abs(aut) * 0.85:
        return "bio_regenerative"
    if aut >= 0.28:
        return "distributed_autonomy"
    if aut <= -0.28:
        return "centralized_scale"
    return "balanced"


def _cosine_2d(a: list[float], b: list[float]) -> float:
    ax, ay = float(a[0]), float(a[1])
    bx, by = float(b[0]), float(b[1])
    na = float(np.hypot(ax, ay))
    nb = float(np.hypot(bx, by))
    if na < 1e-6 or nb < 1e-6:
        return 1.0  # Undifferentiated polities remain mutually compatible
    return float(np.clip((ax * bx + ay * by) / (na * nb), -1.0, 1.0))


# =============================================================================
# 2. Z3 / SymPy SAT + OpenFisca IP vs. Open-Commons Regime Verifier
# =============================================================================

def verify_ip_commons_regime(
    ideology_engine: Any | None,
    institutions_mgr: Any | None,
    states: list[Any],
) -> dict[str, Any]:
    """
    Evaluates statutory rules (`openfisca` formulas) and governing coalition
    axioms (`z3` / SymPy DPLL SAT) across polities to determine the prevailing
    Intellectual Property vs. Knowledge Commons regime.
    """
    enclosure_votes = 0
    commons_votes = 0
    free_inquiry_constitutional = False
    patent_monopoly_claimed = False

    if institutions_mgr is not None:
        for s in states:
            sys_s = institutions_mgr.systems.get(s.id)
            if not sys_s:
                continue
            for r in sys_s.active_rules():
                if r.constitutional and r.subject == "inquiry" and r.kind == "right":
                    free_inquiry_constitutional = True
                if r.subject == "land" and r.kind == "right":
                    enclosure_votes += 1
                if r.subject in ("inquiry", "state") and r.kind in ("right", "duty"):
                    commons_votes += 1

    if ideology_engine is not None:
        for s in states:
            win_ids = set(ideology_engine.polity_coalitions.get(s.id, []))
            for fac in ideology_engine.polity_factions.get(s.id, []):
                if fac.faction_id not in win_ids:
                    continue
                if "private_property_title" in fac.immutable_axioms:
                    enclosure_votes += 2
                    if fac.plastic_norms.get("patent_incentive_horizon", 0.0) > 0.50:
                        patent_monopoly_claimed = True
                if (
                    "anti_enclosure" in fac.immutable_axioms
                    or "open_scientific_inquiry" in fac.immutable_axioms
                    or "amanah_cosmic_trusteeship" in fac.immutable_axioms
                ):
                    commons_votes += 2

    # Formal SAT check: strict patent secrecy on foundational scientific principles
    # conflicts with entrenched constitutional Free Inquiry rights!
    principle_enclosure_admissible = True
    solver_backend = "heuristic"
    if _HAS_Z3:
        solver_backend = "z3"
        solver = _z3.Solver()
        c_inq, p_sec = _z3.Bools("c_inq p_sec")
        solver.add(c_inq == free_inquiry_constitutional)
        solver.add(p_sec == patent_monopoly_claimed)
        solver.add(_z3.Not(_z3.And(c_inq, p_sec)))
        principle_enclosure_admissible = (solver.check() == _z3.sat)
    elif _HAS_SYMPY_SAT:
        solver_backend = "sympy_dpll_sat"
        c_inq, p_sec = symbols("c_inq p_sec")
        f = And(
            c_inq if free_inquiry_constitutional else Not(c_inq),
            p_sec if patent_monopoly_claimed else Not(p_sec),
            Not(And(c_inq, p_sec)),
        )
        principle_enclosure_admissible = bool(satisfiable(f))

    if enclosure_votes > commons_votes + 2 and principle_enclosure_admissible:
        regime = "patent_enclosure"
        artifact_rd_mult = 1.22
        principle_rd_mult = 0.88
        diffusion_rate = 0.42
    elif commons_votes >= enclosure_votes + 2 or not principle_enclosure_admissible:
        regime = "open_knowledge_commons"
        artifact_rd_mult = 1.04
        principle_rd_mult = 1.28
        diffusion_rate = 0.90
    else:
        regime = "hybrid_compulsory_licensing"
        artifact_rd_mult = 1.12
        principle_rd_mult = 1.10
        diffusion_rate = 0.68

    return {
        "regime": regime,
        "artifact_rd_mult": artifact_rd_mult,
        "principle_rd_mult": principle_rd_mult,
        "diffusion_rate": diffusion_rate,
        "principle_enclosure_admissible": principle_enclosure_admissible,
        "solver_backend": solver_backend,
    }


# =============================================================================
# 3. Combinatorial Tech Emergence Engine (Drop-In TechnologyEngine Compatible)
# =============================================================================

class CombinatorialTechEngine:
    """
    Endogenous `networkx.DiGraph` + `rdflib` technology discovery & diffusion
    engine maintaining 100% interface compatibility with `TechnologyEngine`.
    """

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed + 7370)
        self.catalog: dict[str, dict[str, Any]] = COMBINATORIAL_CATALOG

        # Legacy-compatible attributes
        self.unlocked: set[str] = set()
        self.current_research: str | None = "fire"
        self.accumulated_points: float = 0.0
        self._last_synced_points: float = 0.0
        self.total_tech_level: float = 0.0
        # Batch 15A/17: Split canonical (Base 26) vs. composite (Full 206-node catalog) tech levels
        self.canonical_tech_level: float = 0.0
        self.composite_tech_level: float = 0.0

        # Combinatorial DAG & partial progress ledger per frontier node
        self.dag = nx.DiGraph()
        self.node_progress: dict[str, float] = {nid: 0.0 for nid in self.catalog}
        self.active_bottlenecks: dict[str, float] = {
            "celss_scarcity": 0.10,
            "eroi_deficit": 0.15,
            "transit_dv_bottleneck": 0.10,
            "volatile_propellant_need": 0.08,
            "radiation_hazard": 0.08,
            "gravity_well_cost": 0.12,
            "deep_space_lag": 0.05,
            "low_g_divergence": 0.0,
            "climate_stress": 0.25,
        }
        self.ip_regime_state: dict[str, Any] = {
            "regime": "hybrid_compulsory_licensing",
            "artifact_rd_mult": 1.10,
            "principle_rd_mult": 1.10,
            "diffusion_rate": 0.68,
            "principle_enclosure_admissible": True,
            "solver_backend": "sympy_dpll_sat" if not _HAS_Z3 else "z3",
        }

        # Per-polity and per-offworld-colony tech adoption sets (trade diffusion)
        self.polity_techs: dict[int, set[str]] = {}
        self.colony_techs: dict[str, set[str]] = {}
        self.discovery_provenance: list[dict[str, Any]] = []

        # Batch 15B: Sci-Fi Realism State (Equations N1-N5, JSON/pickle-safe primitives)
        self.node_absorption: dict[str, float] = {nid: 0.0 for nid in self.catalog}
        self.polity_doctrines: dict[int, list[float]] = {}
        self.colony_doctrines: dict[str, list[float]] = {}
        self.max_doctrine_divergence: float = 0.0
        self.monoculture_hazard: float = 0.0
        self.polity_monoculture_hazard: dict[int, float] = {}
        self.stranded_capital: float = 0.0
        self.polity_stranded_capital: dict[int, float] = {}
        self.dual_use_pressure: float = 0.0
        self.polity_dual_use_pressure: dict[int, float] = {}
        self.last_new_unlocks: list[str] = []
        self.treaty_coverage: float = 0.0
        # Batch 17: Continuous Carl Sagan Kardashev Float & Megastructure Buildout (eta_m)
        self.megastructure_buildout: dict[str, float] = {}
        self.p_cap_watts: float = KARDASHEV_P0_WATTS
        self.p_actual_watts: float = KARDASHEV_P0_WATTS
        self.p_eff_watts: float = KARDASHEV_P0_WATTS
        self.kardashev_float: float = 0.10
        self.kardashev_class: str = "Kardashev-0"
        self.kardashev_submilestone: str = "Pre-Industrial Thermal & Agrarian"
        self._tree_edges: list[dict[str, Any]] = []
        self._bridge_edges: list[dict[str, Any]] = []

        self._build_dag()

    def __getstate__(self) -> dict[str, Any]:
        return self.__dict__.copy()

    def __setstate__(self, state: dict[str, Any]) -> None:
        self.__dict__.update(state)
        self._ensure_batch15_defaults()

    def _ensure_batch15_defaults(self) -> None:
        """Backwards-compatible migration & safe defaults for older .simworld snapshots."""
        # Always upgrade catalog reference to live 206-node SSOT while keeping unlocked IDs intact
        old_len = len(getattr(self, "catalog", {}) or {})
        self.catalog = COMBINATORIAL_CATALOG
        if not hasattr(self, "node_progress") or self.node_progress is None:
            self.node_progress = {}
        for nid in self.catalog:
            self.node_progress.setdefault(nid, 0.0)
        if not hasattr(self, "node_absorption") or self.node_absorption is None:
            self.node_absorption = {}
        for nid in self.catalog:
            self.node_absorption.setdefault(nid, 0.75 if nid in self.unlocked else 0.0)
        if not hasattr(self, "canonical_tech_level") or not hasattr(self, "composite_tech_level") or old_len != len(self.catalog):
            self._recompute_tech_levels()
            self._build_dag()
        if "deep_space_lag" not in getattr(self, "active_bottlenecks", {}):
            self.active_bottlenecks["deep_space_lag"] = 0.05
        for attr, default in (
            ("polity_doctrines", {}),
            ("colony_doctrines", {}),
            ("polity_monoculture_hazard", {}),
            ("polity_stranded_capital", {}),
            ("polity_dual_use_pressure", {}),
            ("last_new_unlocks", []),
            ("megastructure_buildout", {}),
        ):
            if not hasattr(self, attr) or getattr(self, attr) is None:
                setattr(self, attr, default)
        for attr, default in (
            ("max_doctrine_divergence", 0.0),
            ("monoculture_hazard", 0.0),
            ("stranded_capital", 0.0),
            ("dual_use_pressure", 0.0),
            ("treaty_coverage", 0.0),
            ("p_cap_watts", KARDASHEV_P0_WATTS),
            ("p_actual_watts", KARDASHEV_P0_WATTS),
            ("p_eff_watts", KARDASHEV_P0_WATTS),
            ("kardashev_float", 0.10),
        ):
            if not hasattr(self, attr) or getattr(self, attr) is None:
                setattr(self, attr, default)
        if not hasattr(self, "kardashev_class") or not hasattr(self, "kardashev_submilestone"):
            self.kardashev_class, self.kardashev_submilestone = classify_kardashev(self.kardashev_float)
        if not getattr(self, "_tree_edges", None):
            self._compute_spanning_arborescence()

    def _recompute_tech_levels(self) -> None:
        """Computes canonical (Base 26) and composite (Full Catalog) tech boosts from one source."""
        canon = sum(float(self.catalog[t]["boost"]) for t in self.unlocked if t in CANONICAL_TECH_TREE and t in self.catalog)
        comp = sum(float(self.catalog[t]["boost"]) for t in self.unlocked if t in self.catalog)
        self.canonical_tech_level = float(canon)
        self.composite_tech_level = float(comp)
        self.total_tech_level = float(comp)

    def _update_kardashev_float(
        self,
        dt: float,
        population: float = 20.0,
        solar_system: Any | None = None,
        space_economy: Any | None = None,
    ) -> float:
        """
        Continuous Carl Sagan Kardashev float K(t) = (log10(P_eff) - 6) / 10
        coupled to absorbed 206-node log-power ceiling + megastructure build-out (eta_m).
        """
        clamped_dt = min(5.0, max(0.0, float(dt)))
        # 1. Absorbed log-power sum across all unlocked nodes (no cargo-cult inflation)
        log_pw_sum = 0.0
        mega_watts = 0.0
        for nid in self.unlocked:
            info = self.catalog.get(nid)
            if not info:
                continue
            a_k = float(np.clip(self.node_absorption.get(nid, 0.25), 0.0, 1.0))
            log_pw_sum += float(info.get("log_power_w", 0.0)) * a_k
            p_max = float(info.get("megastructure_p_max_w", 0.0))
            if p_max > 0.0:
                prev_eta = float(self.megastructure_buildout.get(nid, 0.0))
                # Smooth physical build-out ramp (0.045/yr adjusted by absorption)
                eta_next = prev_eta + (1.0 - prev_eta) * min(1.0, (0.045 * (0.4 + 0.6 * a_k)) * clamped_dt)
                eta_next = float(np.clip(eta_next, 0.0, 1.0))
                self.megastructure_buildout[nid] = round(eta_next, 4)
                mega_watts += p_max * a_k * eta_next

        # Keep base exponent bounded safely below float overflow (~10^38 W ceiling)
        base_exp = min(46.0, log_pw_sum * 0.42)
        p_cap = max(KARDASHEV_P0_WATTS, KARDASHEV_P0_WATTS * float(np.exp(base_exp)) + mega_watts)

        # 2. Live utilized power proxy from population, colonies, and orbital solar GW
        pop = max(1.0, float(population))
        per_cap_w = 500.0 * (1.0 + 3.5 * self.progress_fraction() + 18.0 * (self.progress_fraction() ** 2))
        orb_gw = float(getattr(getattr(space_economy, "compute_heat", None), "orbital_solar_gw", 0.0)) if space_economy else 0.0
        col_bonus = 1.0 + (0.25 * len(solar_system.colonies) if (solar_system and getattr(solar_system, "colonies", None)) else 0.0)
        p_actual = max(KARDASHEV_P0_WATTS, pop * per_cap_w * col_bonus + orb_gw * 1.0e9)

        # 3. Effective power bounded between floor * P_cap and P_cap
        p_eff = min(p_cap, max(p_actual, KARDASHEV_PHI_FLOOR * p_cap))
        p_eff = max(1.0e6, p_eff)
        k_val = (float(np.log10(p_eff)) - 6.0) / 10.0
        k_val = float(np.clip(k_val, 0.0, 3.0))

        self.p_cap_watts = p_cap
        self.p_actual_watts = p_actual
        self.p_eff_watts = p_eff
        self.kardashev_float = round(k_val, 4)
        self.kardashev_class, self.kardashev_submilestone = classify_kardashev(k_val)
        return self.kardashev_float

    def compute_offworld_megastructure_capacity(self) -> float:
        """
        Uncapped off-world habitat capacity from absorbed & physically built
        megastructures: sum(K_{m,max} * A_{m,t} * eta_{m,t}).
        """
        cap = 0.0
        for nid, k_max in HABITAT_MEGASTRUCTURE_CAP.items():
            if nid not in self.unlocked:
                continue
            a_k = float(np.clip(self.node_absorption.get(nid, 0.25), 0.0, 1.0))
            eta_m = float(np.clip(self.megastructure_buildout.get(nid, 0.0), 0.0, 1.0))
            cap += float(k_max) * a_k * eta_m
        return float(cap)

    def _compute_spanning_arborescence(self) -> None:
        """
        Splits DAG prerequisite edges into:
          - `tree_edges`: single primary parent per non-root node (clean trunk->limb->fork tree)
          - `bridge_edges`: secondary cross-discipline / principle-bridge links
        """
        tree_edges: list[dict[str, Any]] = []
        bridge_edges: list[dict[str, Any]] = []
        for nid, data in self.catalog.items():
            reqs = [r for r in data.get("prereqs", []) if r in self.catalog]
            if not reqs:
                continue
            # Prefer same-branch parent closest in tier; tie-break canonically by kind/id
            def _parent_score(req_id: str) -> tuple[int, int, int, str]:
                rd = self.catalog[req_id]
                same_branch = 0 if rd["branch"] == data["branch"] else 1
                tier_gap = max(0, int(data["tier"]) - int(rd["tier"]))
                pref_art = 0 if (rd["kind"] == data["kind"]) else 1
                return (same_branch, tier_gap, pref_art, req_id)

            reqs_sorted = sorted(reqs, key=_parent_score)
            primary = reqs_sorted[0]
            tree_edges.append({
                "from": primary,
                "to": nid,
                "kind": "branch_chain",
            })
            for sec in reqs_sorted[1:]:
                sd = self.catalog[sec]
                b_kind = "principle_bridge" if (sd["kind"] == "principle" or data["kind"] == "principle" or sd["branch"] != data["branch"]) else "branch_chain"
                bridge_edges.append({
                    "from": sec,
                    "to": nid,
                    "kind": b_kind,
                })
        self._tree_edges = tree_edges
        self._bridge_edges = bridge_edges

    def _build_dag(self) -> None:
        self.dag.clear()
        for nid, data in self.catalog.items():
            self.dag.add_node(
                nid,
                kind=data["kind"],
                branch=data["branch"],
                tier=data["tier"],
                cost=data["cost"],
                display=data["display"],
            )
        for nid, data in self.catalog.items():
            for req in data["prereqs"]:
                if req in self.catalog:
                    self.dag.add_edge(req, nid)
        self._compute_spanning_arborescence()

    def available_techs(self) -> list[str]:
        """Returns all undiscovered principles & artifacts whose DAG prerequisites are met."""
        avail: list[str] = []
        for nid, data in self.catalog.items():
            if nid not in self.unlocked:
                if all(req in self.unlocked for req in data["prereqs"]):
                    avail.append(nid)
        return avail

    def progress_fraction(self) -> float:
        """Canonical 0..1 civilization progress metric normalized against core tech tiers."""
        canonical_unlocked = sum(1 for k in CANONICAL_TECH_TREE if k in self.unlocked)
        extra_unlocked = sum(1 for k in self.unlocked if k not in CANONICAL_TECH_TREE)
        frac = (canonical_unlocked + 0.35 * extra_unlocked) / float(len(CANONICAL_TECH_TREE))
        return float(min(1.0, frac))

    def compute_bottleneck_pressures(
        self,
        atmosphere: Any | None = None,
        solar_system: Any | None = None,
        celss_engine: Any | None = None,
        spacer_engine: Any | None = None,
    ) -> dict[str, float]:
        climate_stress = 0.20
        if atmosphere is not None:
            climate_stress = float(np.clip(1.0 - float(atmosphere.habitability), 0.05, 1.0))

        celss_scar = 0.08
        eroi_def = 0.15
        rad_haz = 0.08
        vol_need = 0.08
        if celss_engine is not None and celss_engine.habitats:
            habs = list(celss_engine.habitats.values())
            celss_scar = float(max(h.scarcity_index for h in habs))
            min_eroi = float(min(h.eroi for h in habs))
            eroi_def = float(np.clip((10.0 - min_eroi) / 9.0, 0.05, 1.0))
            rad_haz = float(max(h.effective_radiation_dose for h in habs))
            vol_need = float(np.clip(0.15 + 0.65 * celss_scar, 0.05, 1.0))

        dv_bot = 0.12
        grav_cost = 0.15
        deep_lag = 0.08
        if solar_system is not None:
            if solar_system.homeworld_transfers:
                avg_dv = float(np.mean([tw.effective_dv_kms for tw in solar_system.homeworld_transfers.values()]))
                dv_bot = float(np.clip(avg_dv / 22.0, 0.08, 1.0))
            if solar_system.colonies:
                max_tau = max(solar_system.get_light_lag_to_home(bid) for bid in solar_system.colonies)
                deep_lag = float(np.clip(max_tau / 90.0, 0.08, 1.0))
                grav_cost = float(np.clip(0.25 + 0.10 * len(solar_system.colonies), 0.10, 1.0))

        low_g_div = 0.0
        if spacer_engine is not None and spacer_engine.cohorts:
            low_g_div = float(max(c.low_g_adaptation_index for c in spacer_engine.cohorts.values()))

        self.active_bottlenecks = {
            "celss_scarcity": round(celss_scar, 3),
            "eroi_deficit": round(eroi_def, 3),
            "transit_dv_bottleneck": round(dv_bot, 3),
            "volatile_propellant_need": round(vol_need, 3),
            "radiation_hazard": round(rad_haz, 3),
            "gravity_well_cost": round(grav_cost, 3),
            "deep_space_lag": round(deep_lag, 3),
            "low_g_divergence": round(low_g_div, 3),
            "climate_stress": round(climate_stress, 3),
        }
        return self.active_bottlenecks

    def _node_priority_weight(
        self,
        nid: str,
        orgs_engine: Any | None = None,
        lead_doctrine_vec: list[float] | None = None,
    ) -> tuple[float, str]:
        data = self.catalog[nid]
        # Inverse cost baseline so early tiers unlock naturally while bottlenecks steer branches
        cost_weight = 1.0 / (float(data["cost"]) ** 0.42)
        best_tag = "general_curiosity"
        best_tag_val = 0.0
        bottleneck_mult = 1.0
        for tag in data.get("bottleneck_tags", []):
            val = self.active_bottlenecks.get(tag, 0.0)
            bottleneck_mult += 1.45 * val
            if val > best_tag_val:
                best_tag_val = val
                best_tag = tag

        # IP vs. Open-Commons regime multiplier
        if data["kind"] == "principle":
            ip_mult = float(self.ip_regime_state.get("principle_rd_mult", 1.0))
        else:
            ip_mult = float(self.ip_regime_state.get("artifact_rd_mult", 1.0))

        # Equation N2 affinity: doctrine path-dependence bonus/penalty
        doctrine_mult = 1.0
        fork = NODE_DOCTRINE_FORKS.get(nid, "balanced")
        if lead_doctrine_vec and fork != "balanced":
            aut, bio = float(lead_doctrine_vec[0]), float(lead_doctrine_vec[1])
            if fork == "distributed_autonomy":
                doctrine_mult = float(np.clip(1.0 + 0.30 * aut, 0.75, 1.35))
            elif fork == "centralized_scale":
                doctrine_mult = float(np.clip(1.0 - 0.30 * aut, 0.75, 1.35))
            elif fork == "bio_regenerative":
                doctrine_mult = float(np.clip(1.0 + 0.35 * bio, 0.75, 1.40))

        # Kuhnian Genius & School of Thought catalysis
        genius_mult = 1.0
        if orgs_engine is not None:
            n_schools = len(orgs_engine.schools)
            if n_schools > 0:
                genius_mult += min(0.55, 0.12 * n_schools)
            for g in orgs_engine.geniuses.values():
                if not g.active:
                    continue
                if g.domain in ("systems_scientist", "natural_philosopher") and (data["kind"] == "principle" or data["branch"] in ("energy", "space", "bio")):
                    genius_mult += 0.28 * g.breakthrough_power
                elif g.domain in ("political_economist", "macroeconomist", "systems_scientist") and data["branch"] in ("comp", "mats"):
                    genius_mult += 0.22 * g.breakthrough_power

        return float(cost_weight * bottleneck_mult * ip_mult * doctrine_mult * genius_mult), best_tag

    def _edge_trade_weight(self, src_id: int, dst_id: int, spatial_network: Any | None) -> float:
        """Normalized bilateral trade + alliance edge weight W_ij in [0, 1]."""
        if spatial_network is None:
            return 0.45
        w = 0.0
        tg = getattr(spatial_network, "trade_graph", None)
        if tg is not None and tg.has_edge(src_id, dst_id):
            vol = float(tg.edges[src_id, dst_id].get("volume", 8.0))
            w += float(np.clip(vol / 25.0, 0.0, 0.70))
        elif tg is not None and tg.has_edge(dst_id, src_id):
            vol = float(tg.edges[dst_id, src_id].get("volume", 6.0))
            w += float(np.clip(vol / 30.0, 0.0, 0.55))
        ag = getattr(spatial_network, "alliance_graph", None)
        if ag is not None and ag.has_edge(src_id, dst_id):
            w += 0.35
        return float(np.clip(w, 0.0, 1.0))

    def _step_scifi_realism_metrics(
        self,
        dt: float,
        states: list[Any] | None,
        solar_system: Any | None,
        ideology_engine: Any | None,
        institutions_mgr: Any | None,
        new_unlocks: list[str],
    ) -> None:
        """
        Batch 15B Equations N1-N5 (bounded, NaN-free inter-tick updates):
          N1: Absorption & Maturity Gate A_{s,k,t}
          N2: Doctrine Fork Speciation d_{s,t} & Delta_fork
          N3: Scale-Coupled Reliability & Monoculture Hazard H_mono
          N4: Stranded-Capital Transition Shock Xi_strand
          N5: Dual-Use Proliferation Pressure Pi_dual
        """
        self._ensure_batch15_defaults()
        clamped_dt = min(5.0, max(0.05, float(dt)))
        scarcity = float(np.clip(
            0.40 * self.active_bottlenecks.get("celss_scarcity", 0.1)
            + 0.35 * self.active_bottlenecks.get("eroi_deficit", 0.15)
            + 0.25 * self.active_bottlenecks.get("climate_stress", 0.2),
            0.0, 1.0,
        ))
        headroom = float(np.clip(1.0 - 0.75 * scarcity, 0.10, 1.0))
        avg_edu = float(np.clip(
            np.mean([float(getattr(s, "development", 0.25)) for s in states]) if states else 0.25,
            0.08, 1.0,
        ))
        ip_regime = str(self.ip_regime_state.get("regime", "hybrid_compulsory_licensing"))

        # --- N2: Doctrine Fork Speciation (polities & off-world colonies) ---
        all_vecs: list[list[float]] = []
        if states:
            for s in states:
                d_vec = list(self.polity_doctrines.get(s.id, [0.0, 0.0]))
                ideo_aut = 0.0
                ideo_bio = 0.0
                if ideology_engine is not None and hasattr(ideology_engine, "get_polity_coalition_axes"):
                    ax = ideology_engine.get_polity_coalition_axes(s.id) or {}
                    ideo_aut = -float(ax.get("autonomy_vs_centralism", 0.0))
                    ideo_bio = float(ax.get("precaution_vs_acceleration", 0.0)) * -0.5 + float(ax.get("commons_vs_enclosure", 0.0)) * -0.35
                # Homeworld polities have low lag, so ideology & scarcity shape their doctrine
                d_aut = float(np.clip(d_vec[0] + (0.015 * ideo_aut - 0.008 * d_vec[0]) * clamped_dt, -1.0, 1.0))
                d_bio = float(np.clip(d_vec[1] + (0.020 * scarcity + 0.012 * ideo_bio - 0.010 * d_vec[1]) * clamped_dt, -1.0, 1.0))
                self.polity_doctrines[s.id] = [round(d_aut, 4), round(d_bio, 4)]
                all_vecs.append(self.polity_doctrines[s.id])

        if solar_system is not None and getattr(solar_system, "colonies", None):
            for bid in solar_system.colonies:
                tau = float(solar_system.get_light_lag_to_home(bid))
                c_vec = list(self.colony_doctrines.get(bid, [0.0, 0.0]))
                lag_push = float(np.tanh(tau / 25.0))
                c_aut = float(np.clip(c_vec[0] + (0.045 * lag_push - 0.008 * c_vec[0]) * clamped_dt, -1.0, 1.0))
                c_bio = float(np.clip(c_vec[1] + (0.032 * scarcity - 0.008 * c_vec[1]) * clamped_dt, -1.0, 1.0))
                self.colony_doctrines[bid] = [round(c_aut, 4), round(c_bio, 4)]
                all_vecs.append(self.colony_doctrines[bid])

        max_div = 0.0
        for i in range(len(all_vecs)):
            for j in range(i + 1, len(all_vecs)):
                dv = 0.5 * float(np.hypot(all_vecs[i][0] - all_vecs[j][0], all_vecs[i][1] - all_vecs[j][1]))
                if dv > max_div:
                    max_div = dv
        self.max_doctrine_divergence = round(float(np.clip(max_div, 0.0, 1.414)), 3)

        # --- N1: Absorption & Maturity Gate A_{s,k,t} ---
        r_abs = 0.14
        for nid in self.unlocked:
            data = self.catalog[nid]
            tier_thresh = -0.35 + 0.42 * float(data["tier"])
            inst_fit = 0.45 if (data["kind"] == "principle" and ip_regime == "open_knowledge_commons") else (
                0.25 if ip_regime == "hybrid_compulsory_licensing" else (-0.15 if data["kind"] == "principle" else 0.30)
            )
            z = 1.9 * avg_edu + 1.3 * headroom + inst_fit - tier_thresh
            a_star = 1.0 / (1.0 + float(np.exp(-np.clip(z, -8.0, 8.0))))
            cur_a = float(self.node_absorption.get(nid, 0.15 if nid in new_unlocks else 0.40))
            nxt_a = cur_a + (a_star - cur_a) * min(1.0, r_abs * clamped_dt)
            self.node_absorption[nid] = round(float(np.clip(nxt_a, 0.05, 1.0)), 3)

        # --- N3: Scale-Coupled Reliability & Monoculture Hazard H_mono ---
        env_stress = float(np.clip(
            0.5 * self.active_bottlenecks.get("climate_stress", 0.2)
            + 0.5 * self.active_bottlenecks.get("radiation_hazard", 0.1),
            0.0, 1.0,
        ))
        n_active = float(len(self.unlocked))
        high_tier_frac = sum(1 for t in self.unlocked if self.catalog[t]["tier"] >= 3) / max(1.0, n_active)
        if states:
            h_vals: list[float] = []
            for s in states:
                d_vec = self.polity_doctrines.get(s.id, [0.0, 0.0])
                # Centralized doctrines carry higher monoculture concentration; distributed/autonomous reduce it
                conc_stack = float(np.clip(0.55 - 0.32 * d_vec[0] + 0.25 * high_tier_frac, 0.18, 0.98))
                maint = float(np.clip(0.28 + 0.45 * float(getattr(s, "development", 0.2)) - 0.25 * float(getattr(s, "instability", 0.2)), 0.05, 0.85))
                scale_term = (max(1.0, n_active) / 14.0) ** 1.18
                raw_h = 0.095 * scale_term * conc_stack * (1.0 + 0.65 * env_stress) * (1.0 - maint)
                h_s = float(np.clip(1.0 - np.exp(-max(0.0, raw_h)), 0.0, 0.85))
                self.polity_monoculture_hazard[s.id] = round(h_s, 3)
                h_vals.append(h_s)
            self.monoculture_hazard = round(float(np.mean(h_vals)), 3)
        else:
            raw_h = 0.08 * ((max(1.0, n_active) / 14.0) ** 1.18) * (0.5 + 0.25 * high_tier_frac) * (1.0 + 0.5 * env_stress)
            self.monoculture_hazard = round(float(np.clip(1.0 - np.exp(-raw_h), 0.0, 0.85)), 3)

        # --- N4: Stranded-Capital Transition Shock Xi_strand ---
        decay_xi = float(np.exp(-0.18 * clamped_dt))
        spike_xi = 0.0
        for nid in new_unlocks:
            sig = float(DISPLACEMENT_COEFF.get(nid, 0.0))
            if sig > 0.0:
                abs_k = float(self.node_absorption.get(nid, 0.25))
                spike_xi += sig * abs_k * 0.45
        self.stranded_capital = round(float(np.clip(self.stranded_capital * decay_xi + spike_xi, 0.0, 1.0)), 3)
        if states:
            for s in states:
                prev_xi = float(self.polity_stranded_capital.get(s.id, 0.0))
                local_exp = 0.65 + 0.70 * float(getattr(s, "development", 0.25))
                self.polity_stranded_capital[s.id] = round(
                    float(np.clip(prev_xi * decay_xi + spike_xi * local_exp, 0.0, 1.0)), 3
                )

        # --- N5: Dual-Use Proliferation Pressure Pi_dual ---
        max_lag_ratio = float(self.active_bottlenecks.get("deep_space_lag", 0.05))
        encl_flag = 1.0 if ip_regime == "patent_enclosure" else 0.0
        treaty_cov = float(np.clip(self.treaty_coverage, 0.0, 1.0))
        base_dual = 0.0
        for nid in self.unlocked:
            psi_d = float(DUAL_USE_RISK.get(nid, 0.0))
            if psi_d > 0.0:
                base_dual += psi_d * float(self.node_absorption.get(nid, 0.25)) * (1.0 - treaty_cov) * 0.16
        pi_dual = base_dual * (1.0 + 0.55 * max_lag_ratio + 0.35 * encl_flag)
        self.dual_use_pressure = round(float(np.clip(pi_dual, 0.0, 1.5)), 3)
        if states:
            for s in states:
                self.polity_dual_use_pressure[s.id] = round(
                    float(np.clip(pi_dual * (0.75 + 0.5 * float(getattr(s, "development", 0.25))), 0.0, 1.5)), 3
                )

    def _diffuse_across_networks(
        self,
        dt: float,
        states: list[Any],
        solar_system: Any | None,
        spatial_network: Any | None,
    ) -> None:
        if not states or not self.unlocked:
            return
        diff_rate = float(self.ip_regime_state.get("diffusion_rate", 0.68))

        for s in states:
            self.polity_techs.setdefault(s.id, set())

        # Leading polity adopts newly unlocked frontier techs immediately; others adopt via weighted trade/alliance network
        lead_state = max(states, key=lambda s: float(s.development))
        self.polity_techs[lead_state.id].update(self.unlocked)
        lead_doc = self.polity_doctrines.get(lead_state.id, [0.0, 0.0])

        for s in states:
            if s.id == lead_state.id:
                continue
            missing = self.unlocked - self.polity_techs[s.id]
            if not missing:
                continue
            w_ij = self._edge_trade_weight(lead_state.id, s.id, spatial_network)
            my_doc = self.polity_doctrines.get(s.id, [0.0, 0.0])
            doc_compat = max(0.15, 0.5 * (1.0 + _cosine_2d(lead_doc, my_doc)))
            adopt_prob = min(0.95, diff_rate * (0.25 + 0.75 * w_ij) * doc_compat * (0.35 + 0.55 * float(s.development)) * dt)
            for tid in list(missing):
                if self.rng.random() < adopt_prob:
                    self.polity_techs[s.id].add(tid)

        if solar_system is not None:
            for bid, col in solar_system.colonies.items():
                c_set = self.colony_techs.setdefault(bid, set())
                sponsor_set = self.polity_techs.get(col.sponsor_polity_id, self.unlocked)
                missing_col = sponsor_set - c_set
                tau = solar_system.get_light_lag_to_home(bid)
                s_doc = self.polity_doctrines.get(col.sponsor_polity_id, [0.0, 0.0])
                c_doc = self.colony_doctrines.get(bid, [0.0, 0.0])
                doc_compat = max(0.15, 0.5 * (1.0 + _cosine_2d(s_doc, c_doc)))
                # Principles transmit at speed of light; heavy artifacts require orbital freight transfer
                for tid in list(missing_col):
                    kind = self.catalog.get(tid, {}).get("kind", "artifact")
                    lag_drag = float(np.exp(-(0.005 if kind == "principle" else 0.030) * tau))
                    if self.rng.random() < min(0.95, diff_rate * lag_drag * doc_compat * (0.35 + 0.5 * dt)):
                        c_set.add(tid)

    def update(
        self,
        dt: float,
        population: float,
        instability: float,
        year: float = 0.0,
        states: list[Any] | None = None,
        atmosphere: Any | None = None,
        solar_system: Any | None = None,
        celss_engine: Any | None = None,
        spacer_engine: Any | None = None,
        ideology_engine: Any | None = None,
        orgs_engine: Any | None = None,
        institutions_mgr: Any | None = None,
        spatial_network: Any | None = None,
        space_economy: Any | None = None,
        kg: Any | None = None,
    ) -> list[dict[str, Any]]:
        """
        Advances combinatorial R&D across the frontier DAG, unlocks completed
        scientific principles & engineering artifacts, diffuses techs across
        polities/colonies, and logs RDF triples.
        """
        events: list[dict[str, Any]] = []
        if dt <= 0:
            return events

        # 1. Refresh bottleneck pressures & IP vs. Commons statutory regime
        self._ensure_batch15_defaults()
        self.compute_bottleneck_pressures(atmosphere, solar_system, celss_engine, spacer_engine)
        if states:
            self.ip_regime_state = verify_ip_commons_regime(ideology_engine, institutions_mgr, states)
        lead_doc_vec = None
        if states:
            lead_s = max(states, key=lambda s: float(getattr(s, "development", 0.0)))
            lead_doc_vec = self.polity_doctrines.get(lead_s.id)

        # 2. Compute aggregate civilization research flow (gradual early accumulation, scaling at industrial/urban scale)
        pop_val = max(1.0, float(population))
        base_rate = 3.2 + (pop_val ** 0.52) * 2.5e-3 + (max(0.0, pop_val - 5_000.0) ** 0.58) * 0.024
        literacy_mult = 1.0 + 3.2 * self.progress_fraction() + (0.45 if "printing" in self.unlocked else 0.0) + (0.85 if "computers" in self.unlocked else 0.0)
        stability_factor = max(0.05, 1.0 - 0.72 * float(instability))
        offworld_lab_bonus = 1.0 + (0.08 * len(solar_system.colonies) if solar_system else 0.0)

        total_points_dt = base_rate * literacy_mult * stability_factor * offworld_lab_bonus * dt
        external_bonus = max(0.0, float(self.accumulated_points) - float(self._last_synced_points))
        distributable = total_points_dt + external_bonus
        tick_new_unlocks: list[str] = []

        # 3. Allocate R&D hazard weights across available combinatorial frontier (with tier-overflow cascade)
        cascade_round = 0
        while distributable > 1e-6 and cascade_round < 10:
            cascade_round += 1
            avail = self.available_techs()
            if not avail:
                self.current_research = None
                break

            weights_and_drivers = {nid: self._node_priority_weight(nid, orgs_engine, lead_doc_vec) for nid in avail}
            total_w = sum(w for w, _ in weights_and_drivers.values()) or 1.0

            newly_unlocked: list[tuple[str, str]] = []
            overflow_pool = 0.0
            for nid in avail:
                w, driver_tag = weights_and_drivers[nid]
                alloc = distributable * (w / total_w)
                cost = float(self.catalog[nid]["cost"])
                new_prog = self.node_progress.get(nid, 0.0) + alloc
                if new_prog >= cost:
                    overflow_pool += (new_prog - cost)
                    self.node_progress[nid] = cost
                    newly_unlocked.append((nid, driver_tag))
                else:
                    self.node_progress[nid] = new_prog

            if not newly_unlocked:
                distributable = 0.0
                break

            # 4. Process unlocks & record causal provenance in RDFLib
            for nid, driver_tag in newly_unlocked:
                info = self.catalog[nid]
                self.unlocked.add(nid)
                tick_new_unlocks.append(nid)
                self._recompute_tech_levels()

                prov_rec = {
                    "id": nid,
                    "display": info["display"],
                    "kind": info["kind"],
                    "branch": info["branch"],
                    "tier": info["tier"],
                    "year": round(float(year), 1),
                    "prereqs": list(info["prereqs"]),
                    "bottleneck_driver": driver_tag,
                    "ip_regime": self.ip_regime_state["regime"],
                }
                self.discovery_provenance.append(prov_rec)

                if kg is not None:
                    try:
                        from engine.knowledge_graph import SIM
                    except ImportError:
                        from planet_sim.engine.knowledge_graph import SIM
                    safe_id = re.sub(r"[^A-Za-z0-9_]", "_", nid)
                    t_uri = SIM[f"Tech_{safe_id}"]
                    rdf_cls = SIM.ScientificPrinciple if info["kind"] == "principle" else SIM.EngineeringArtifact
                    kg.graph.add((t_uri, RDF.type, rdf_cls))
                    kg.graph.add((t_uri, RDFS.label, Literal(info["display"])))
                    kg.graph.add((t_uri, SIM.drivenByBottleneck, Literal(driver_tag)))
                    kg.graph.add((t_uri, SIM.governedByIPRegime, Literal(self.ip_regime_state["regime"])))
                    for req in info["prereqs"]:
                        safe_req = re.sub(r"[^A-Za-z0-9_]", "_", req)
                        kg.graph.add((t_uri, SIM.hasPrerequisite, SIM[f"Tech_{safe_req}"]))

                kind_label = "Scientific Principle" if info["kind"] == "principle" else "Combinatorial Invention"
                events.append({
                    "type": "tech",
                    "severity": "major" if info["tier"] >= 4 or nid in SPACEFARING_ARTIFACTS else "minor",
                    "id": nid,
                    "name": info["display"],
                    "kind": info["kind"],
                    "branch": info["branch"],
                    "causes": ["technological_research", "celss_scarcity" if driver_tag == "celss_scarcity" else "kuhnian_paradigm_shift"],
                    "msg": (
                        f"{kind_label}! Unlocked {info['display']} ({info['branch'].upper()} T{info['tier']}, "
                        f"driver: {driver_tag.replace('_', ' ')}, regime: {self.ip_regime_state['regime'].replace('_', ' ')})."
                    ),
                })

            distributable = overflow_pool

        # Update current_research pointer after unlocks
        rem_avail = self.available_techs()
        if rem_avail:
            rem_avail.sort(key=lambda n: self.catalog[n]["cost"] - self.node_progress.get(n, 0.0))
            self.current_research = rem_avail[0]
            self.accumulated_points = float(self.node_progress.get(self.current_research, 0.0))
        else:
            self.current_research = None
            self.accumulated_points = 0.0
        self._last_synced_points = float(self.accumulated_points)

        # 5. Update Batch 15B sci-fi realism metrics (N1-N5), Kardashev float K(t), & diffuse across networks
        self.last_new_unlocks = list(tick_new_unlocks)
        self._step_scifi_realism_metrics(
            dt, states, solar_system, ideology_engine, institutions_mgr, tick_new_unlocks
        )
        self._update_kardashev_float(dt, population=population, solar_system=solar_system, space_economy=space_economy)
        if states:
            self._diffuse_across_networks(dt, states, solar_system, spatial_network)

        return events

    def to_dict(self) -> dict[str, Any]:
        """Legacy-compatible telemetry dict consumed by existing HUD panels."""
        self._ensure_batch15_defaults()
        curr_cost = self.catalog[self.current_research]["cost"] if self.current_research else 0
        curr_pts = self.node_progress.get(self.current_research, 0.0) if self.current_research else self.accumulated_points
        return {
            "unlocked": sorted(list(self.unlocked)),
            "available": self.available_techs(),
            "current": self.current_research,
            "current_display": self.catalog[self.current_research]["display"] if self.current_research else "Complete",
            "current_cost": curr_cost,
            "points": round(float(curr_pts), 1),
            "progress_fraction": round(self.progress_fraction(), 3),
            "total_tech_level": round(self.total_tech_level, 3),
            "canonical_tech_level": round(self.canonical_tech_level, 3),
            "composite_tech_level": round(self.composite_tech_level, 3),
            "total_nodes": len(self.catalog),
            "kardashev_float": round(self.kardashev_float, 4),
            "kardashev_class": self.kardashev_class,
            "kardashev_submilestone": self.kardashev_submilestone,
            "p_eff_watts": self.p_eff_watts,
            "p_cap_watts": self.p_cap_watts,
            "p_actual_watts": self.p_actual_watts,
            "offworld_mega_capacity": self.compute_offworld_megastructure_capacity(),
            "ip_regime": self.ip_regime_state["regime"],
            "unlocked_principles": sorted([t for t in self.unlocked if self.catalog.get(t, {}).get("kind") == "principle"]),
            "unlocked_space_artifacts": sorted([t for t in self.unlocked if t in SPACEFARING_ARTIFACTS]),
            "monoculture_hazard": round(self.monoculture_hazard, 3),
            "stranded_capital": round(self.stranded_capital, 3),
            "dual_use_pressure": round(self.dual_use_pressure, 3),
            "max_doctrine_divergence": round(self.max_doctrine_divergence, 3),
        }

    def dag_summary_dict(self) -> dict[str, Any]:
        """Single source of truth for the combinatorial DAG, spanning tree, bridges & N1-N5 metrics."""
        self._ensure_batch15_defaults()
        avail = set(self.available_techs())
        unlock_years = {
            str(r.get("id")): r.get("year")
            for r in (self.discovery_provenance or [])
            if r.get("id")
        }
        drivers_by_id = {
            str(r.get("id")): r.get("bottleneck_driver")
            for r in (self.discovery_provenance or [])
            if r.get("id")
        }
        nodes_out = []
        for nid, data in self.catalog.items():
            status = "unlocked" if nid in self.unlocked else ("frontier" if nid in avail else "locked")
            prog = 1.0 if status == "unlocked" else round(
                min(0.99, self.node_progress.get(nid, 0.0) / max(1.0, float(data["cost"]))), 3
            )
            abs_val = round(float(self.node_absorption.get(nid, 0.0)), 3) if status == "unlocked" else 0.0
            rel_val = round(max(0.05, 1.0 - self.monoculture_hazard * (1.0 if data["tier"] >= 3 else 0.45)), 3)
            nodes_out.append({
                "id": nid,
                "display": data["display"],
                "desc": data.get("desc", ""),
                "kind": data["kind"],
                "branch": data["branch"],
                "doctrine_fork": NODE_DOCTRINE_FORKS.get(nid, "balanced"),
                "tier": data["tier"],
                "cost": data["cost"],
                "boost": data["boost"],
                "status": status,
                "progress": prog,
                "absorption": abs_val,
                "reliability": rel_val,
                "displacement": round(float(DISPLACEMENT_COEFF.get(nid, 0.0)), 2),
                "dual_use_risk": round(float(DUAL_USE_RISK.get(nid, 0.0)), 2),
                "unlock_year": unlock_years.get(nid),
                "bottleneck_driver": drivers_by_id.get(nid),
                "log_power_w": round(float(data.get("log_power_w", 0.0)), 3),
                "megastructure_p_max_w": float(data.get("megastructure_p_max_w", 0.0)),
                "eta_buildout": round(float(self.megastructure_buildout.get(nid, 0.0)), 3),
                "prereqs": list(data["prereqs"]),
                "bottleneck_tags": list(data.get("bottleneck_tags", [])),
            })

        mean_abs = (
            round(float(np.mean([self.node_absorption.get(t, 0.0) for t in self.unlocked])), 3)
            if self.unlocked else 0.0
        )

        return {
            "total_nodes": len(self.catalog),
            "unlocked_count": len(self.unlocked),
            "canonical_tech_level": round(self.canonical_tech_level, 3),
            "composite_tech_level": round(self.composite_tech_level, 3),
            "kardashev_float": round(self.kardashev_float, 4),
            "kardashev_class": self.kardashev_class,
            "kardashev_submilestone": self.kardashev_submilestone,
            "p_eff_watts": self.p_eff_watts,
            "p_cap_watts": self.p_cap_watts,
            "p_actual_watts": self.p_actual_watts,
            "offworld_mega_capacity": self.compute_offworld_megastructure_capacity(),
            "principle_count": sum(1 for d in self.catalog.values() if d["kind"] == "principle"),
            "unlocked_principles": sum(
                1 for nid in self.unlocked if self.catalog.get(nid, {}).get("kind") == "principle"
            ),
            "ip_regime": dict(self.ip_regime_state),
            "active_bottlenecks": dict(self.active_bottlenecks),
            "mean_absorption": mean_abs,
            "monoculture_hazard": round(self.monoculture_hazard, 3),
            "stranded_capital": round(self.stranded_capital, 3),
            "dual_use_pressure": round(self.dual_use_pressure, 3),
            "treaty_coverage": round(self.treaty_coverage, 3),
            "max_doctrine_divergence": round(self.max_doctrine_divergence, 3),
            "polity_doctrines": {
                str(pid): {"vec": list(vec), "label": _doctrine_label(vec)}
                for pid, vec in self.polity_doctrines.items()
            },
            "colony_doctrines": {
                bid: {"vec": list(vec), "label": _doctrine_label(vec)}
                for bid, vec in self.colony_doctrines.items()
            },
            "polity_adoption_counts": {str(pid): len(tset) for pid, tset in self.polity_techs.items()},
            "colony_adoption_counts": {bid: len(tset) for bid, tset in self.colony_techs.items()},
            "recent_discoveries": self.discovery_provenance[-12:],
            "relations": list(TREE_RELATIONS),
            "nodes": nodes_out,
            "tree_edges": list(self._tree_edges),
            "bridge_edges": list(self._bridge_edges),
        }
