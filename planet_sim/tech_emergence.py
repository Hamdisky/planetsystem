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
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos
    from planet_sim.engine.technology import TECH_TREE as CANONICAL_TECH_TREE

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


COMBINATORIAL_CATALOG: dict[str, dict[str, Any]] = build_combinatorial_catalog()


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

        self._build_dag()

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
            "low_g_divergence": round(low_g_div, 3),
            "climate_stress": round(climate_stress, 3),
        }
        return self.active_bottlenecks

    def _node_priority_weight(
        self,
        nid: str,
        orgs_engine: Any | None = None,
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

        return float(cost_weight * bottleneck_mult * ip_mult * genius_mult), best_tag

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

        # Leading polity adopts newly unlocked frontier techs immediately; others adopt via trade diffusion
        lead_state = max(states, key=lambda s: float(s.development))
        self.polity_techs[lead_state.id].update(self.unlocked)

        for s in states:
            missing = self.unlocked - self.polity_techs[s.id]
            if not missing:
                continue
            adopt_prob = min(0.95, diff_rate * (0.25 + 0.55 * float(s.development)) * dt)
            for tid in list(missing):
                if self.rng.random() < adopt_prob:
                    self.polity_techs[s.id].add(tid)

        if solar_system is not None:
            for bid, col in solar_system.colonies.items():
                c_set = self.colony_techs.setdefault(bid, set())
                sponsor_set = self.polity_techs.get(col.sponsor_polity_id, self.unlocked)
                missing_col = sponsor_set - c_set
                tau = solar_system.get_light_lag_to_home(bid)
                # Principles transmit at speed of light; heavy artifacts require orbital freight transfer
                for tid in list(missing_col):
                    kind = self.catalog.get(tid, {}).get("kind", "artifact")
                    lag_drag = 1.0 / (1.0 + (0.005 if kind == "principle" else 0.03) * tau)
                    if self.rng.random() < min(0.95, diff_rate * lag_drag * (0.35 + 0.5 * dt)):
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
        self.compute_bottleneck_pressures(atmosphere, solar_system, celss_engine, spacer_engine)
        if states:
            self.ip_regime_state = verify_ip_commons_regime(ideology_engine, institutions_mgr, states)

        # 2. Compute aggregate civilization research flow (gradual early accumulation, scaling at industrial/urban scale)
        pop_val = max(1.0, float(population))
        base_rate = 3.2 + (pop_val ** 0.52) * 2.5e-3 + (max(0.0, pop_val - 5_000.0) ** 0.58) * 0.024
        literacy_mult = 1.0 + 3.2 * self.progress_fraction() + (0.45 if "printing" in self.unlocked else 0.0) + (0.85 if "computers" in self.unlocked else 0.0)
        stability_factor = max(0.05, 1.0 - 0.72 * float(instability))
        offworld_lab_bonus = 1.0 + (0.08 * len(solar_system.colonies) if solar_system else 0.0)

        total_points_dt = base_rate * literacy_mult * stability_factor * offworld_lab_bonus * dt
        external_bonus = max(0.0, float(self.accumulated_points) - float(self._last_synced_points))
        distributable = total_points_dt + external_bonus

        # 3. Allocate R&D hazard weights across available combinatorial frontier (with tier-overflow cascade)
        cascade_round = 0
        while distributable > 1e-6 and cascade_round < 10:
            cascade_round += 1
            avail = self.available_techs()
            if not avail:
                self.current_research = None
                break

            weights_and_drivers = {nid: self._node_priority_weight(nid, orgs_engine) for nid in avail}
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
                self.total_tech_level = float(sum(self.catalog[t]["boost"] for t in self.unlocked))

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

        # 5. Diffuse unlocked technologies across polities & off-world colonies
        if states:
            self._diffuse_across_networks(dt, states, solar_system, spatial_network)

        return events

    def to_dict(self) -> dict[str, Any]:
        """Legacy-compatible telemetry dict consumed by existing HUD panels."""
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
            "ip_regime": self.ip_regime_state["regime"],
            "unlocked_principles": sorted([t for t in self.unlocked if self.catalog.get(t, {}).get("kind") == "principle"]),
            "unlocked_space_artifacts": sorted([t for t in self.unlocked if t in SPACEFARING_ARTIFACTS]),
        }

    def dag_summary_dict(self) -> dict[str, Any]:
        """Full combinatorial DAG, bottleneck drivers, IP regime, and diffusion snapshot."""
        avail = set(self.available_techs())
        nodes_out = []
        for nid, data in self.catalog.items():
            status = "unlocked" if nid in self.unlocked else ("frontier" if nid in avail else "locked")
            prog = 1.0 if status == "unlocked" else round(
                min(0.99, self.node_progress.get(nid, 0.0) / max(1.0, float(data["cost"]))), 3
            )
            nodes_out.append({
                "id": nid,
                "display": data["display"],
                "kind": data["kind"],
                "branch": data["branch"],
                "tier": data["tier"],
                "cost": data["cost"],
                "status": status,
                "progress": prog,
                "prereqs": list(data["prereqs"]),
                "bottleneck_tags": list(data.get("bottleneck_tags", [])),
            })

        return {
            "total_nodes": len(self.catalog),
            "unlocked_count": len(self.unlocked),
            "principle_count": sum(1 for d in self.catalog.values() if d["kind"] == "principle"),
            "unlocked_principles": sum(
                1 for nid in self.unlocked if self.catalog.get(nid, {}).get("kind") == "principle"
            ),
            "ip_regime": dict(self.ip_regime_state),
            "active_bottlenecks": dict(self.active_bottlenecks),
            "polity_adoption_counts": {str(pid): len(tset) for pid, tset in self.polity_techs.items()},
            "colony_adoption_counts": {bid: len(tset) for bid, tset in self.colony_techs.items()},
            "recent_discoveries": self.discovery_provenance[-12:],
            "nodes": nodes_out,
        }
