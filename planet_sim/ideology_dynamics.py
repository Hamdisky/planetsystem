"""
planet_sim/ideology_dynamics.py
Drift–Coalition–Schism Socio-Epistemic Engine (100% Torch-Free, Zero-LLM).

Couples `prior_embeddings/` (128-dim semantic vectors + 6 structural axes) directly
to institutional politics, `python-constraint` coalition solving, Z3/SAT basic-structure
invariants, `networkx` ideological genealogy DAGs, and `rdflib` provenance triples.

Tradition Archetypes:
  - marxist             : Historical Materialism & Anti-Enclosure Commons
  - postcolonial        : Postcolonial Critique & Plurinational Hybridity
  - decolonial          : Decolonial Pluriversalism & Ecological Reciprocity
  - islamic_maqasid     : Islamic Jurisprudence (Maqasid al-Shari'ah & Waqf Trusteeship)
  - liberal_republican  : Liberal Constitutionalism & Republican Statecraft
  - humanist            : Cosmopolitan Humanism & Universal Flourishing
  - critical_theory     : Critical Theory & Anti-Surveillance Technocritique
  - science_cosmos      : Epistemic Rationalism & Cosmic Systems Paradigm
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

try:
    from engine.repo_loader import init_refinement_repos
    from prior_loader import (
        CANONICAL_STRUCTURAL_AXES,
        PriorEmbeddingSpace,
        cosine_similarity,
        drift_vector,
        get_prior_space,
        interpolate_vectors,
        normalize_vec,
        structural_axis_distance,
    )
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos
    from planet_sim.prior_loader import (
        CANONICAL_STRUCTURAL_AXES,
        PriorEmbeddingSpace,
        cosine_similarity,
        drift_vector,
        get_prior_space,
        interpolate_vectors,
        normalize_vec,
        structural_axis_distance,
    )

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
        from sympy.logic.boolalg import And, Not
        from sympy.logic.inference import satisfiable
        _HAS_SYMPY_SAT = True
    except Exception:
        _HAS_SYMPY_SAT = False


# =============================================================================
# 1. Operational Tradition Profiles (Rigid Core Axioms vs. Plastic Norms)
# =============================================================================

TRADITION_ARCHETYPES: dict[str, dict[str, Any]] = {
    "marxist": {
        "display_name": "Marxist / Socialist",
        "short_tag": "Marxist",
        "centroid_weights": {"political_economy_inequality": 0.75, "critical_surveillance_tech": 0.25},
        "axis_offsets": {
            "commons_vs_enclosure": -0.68,
            "autonomy_vs_centralism": -0.10,
            "social_solidarity_vs_individualism": -0.72,
            "orthodoxy_vs_syncretism": -0.15,
            "precaution_vs_acceleration": +0.12,
            "institutional_order_vs_critical_rupture": +0.62,
        },
        "immutable_axioms": {"anti_enclosure", "labor_surplus_redistribution"},
        "plastic_norms": {
            "automated_worker_councils": 0.35,
            "industrial_central_planning": 0.40,
            "orbital_guild_syndicalism": 0.15,
        },
        "color": "#ef4444",
    },
    "postcolonial": {
        "display_name": "Postcolonial Nationalist",
        "short_tag": "Postcolonial",
        "centroid_weights": {"postcolonial_decolonial": 0.70, "constitutional_law": 0.30},
        "axis_offsets": {
            "commons_vs_enclosure": -0.35,
            "autonomy_vs_centralism": -0.62,
            "social_solidarity_vs_individualism": -0.40,
            "orthodoxy_vs_syncretism": +0.48,
            "precaution_vs_acceleration": -0.15,
            "institutional_order_vs_critical_rupture": +0.42,
        },
        "immutable_axioms": {"anti_imperial_extraction", "asymmetric_devolution"},
        "plastic_norms": {
            "creole_legal_hybridity": 0.50,
            "protective_periphery_tariffs": 0.45,
            "diaspora_federation_ties": 0.30,
        },
        "color": "#f59e0b",
    },
    "decolonial": {
        "display_name": "Indigenous & Ecological",
        "short_tag": "Decolonial",
        "centroid_weights": {"postcolonial_decolonial": 0.80, "general_intellectual": 0.20},
        "axis_offsets": {
            "commons_vs_enclosure": -0.72,
            "autonomy_vs_centralism": -0.75,
            "social_solidarity_vs_individualism": -0.60,
            "orthodoxy_vs_syncretism": +0.35,
            "precaution_vs_acceleration": -0.68,
            "institutional_order_vs_critical_rupture": +0.58,
        },
        "immutable_axioms": {"non_commodification_of_nature", "asymmetric_devolution"},
        "plastic_norms": {
            "bioregional_reciprocity": 0.65,
            "pluriversal_constituent_courts": 0.55,
            "closed_loop_habitat_ethic": 0.40,
        },
        "color": "#10b981",
    },
    "islamic_maqasid": {
        "display_name": "Islamic Jurisprudence & Waqf",
        "short_tag": "Islamic Maqasid",
        "centroid_weights": {"islamic_thought": 0.78, "constitutional_law": 0.22},
        "axis_offsets": {
            "commons_vs_enclosure": -0.48,
            "autonomy_vs_centralism": -0.15,
            "social_solidarity_vs_individualism": -0.58,
            "orthodoxy_vs_syncretism": -0.42,
            "precaution_vs_acceleration": -0.32,
            "institutional_order_vs_critical_rupture": -0.18,
        },
        "immutable_axioms": {"ban_on_riba", "amanah_cosmic_trusteeship", "zakat_welfare_floor"},
        "plastic_norms": {
            "orbital_chronometry_fiqh": 0.20,
            "waqf_celss_endowments": 0.60,
            "shura_parliamentary_ijma": 0.50,
        },
        "color": "#22c55e",
    },
    "liberal_republican": {
        "display_name": "Liberal Constitutional",
        "short_tag": "Liberal-Republican",
        "centroid_weights": {"liberal_republican_statecraft": 0.65, "constitutional_law": 0.35},
        "axis_offsets": {
            "commons_vs_enclosure": +0.58,
            "autonomy_vs_centralism": +0.25,
            "social_solidarity_vs_individualism": +0.62,
            "orthodoxy_vs_syncretism": -0.05,
            "precaution_vs_acceleration": +0.35,
            "institutional_order_vs_critical_rupture": -0.45,
        },
        "immutable_axioms": {"private_property_title", "separation_of_powers"},
        "plastic_norms": {
            "patent_incentive_horizon": 0.55,
            "chartered_venture_credit": 0.50,
            "judicial_rights_review": 0.65,
        },
        "color": "#38bdf8",
    },
    "humanist": {
        "display_name": "Civic Humanist",
        "short_tag": "Humanist",
        "centroid_weights": {"general_intellectual": 0.65, "liberal_republican_statecraft": 0.35},
        "axis_offsets": {
            "commons_vs_enclosure": -0.22,
            "autonomy_vs_centralism": -0.18,
            "social_solidarity_vs_individualism": -0.15,
            "orthodoxy_vs_syncretism": +0.38,
            "precaution_vs_acceleration": -0.20,
            "institutional_order_vs_critical_rupture": -0.22,
        },
        "immutable_axioms": {"universal_human_dignity", "zakat_welfare_floor"},
        "plastic_norms": {
            "universal_basic_dividend": 0.60,
            "open_cultural_commons": 0.55,
            "crew_bioethics_charter": 0.50,
        },
        "color": "#a855f7",
    },
    "critical_theory": {
        "display_name": "Labor & Social Democratic",
        "short_tag": "Critical Theory",
        "centroid_weights": {"critical_surveillance_tech": 0.75, "political_economy_inequality": 0.25},
        "axis_offsets": {
            "commons_vs_enclosure": -0.44,
            "autonomy_vs_centralism": -0.52,
            "social_solidarity_vs_individualism": -0.35,
            "orthodoxy_vs_syncretism": +0.30,
            "precaution_vs_acceleration": -0.45,
            "institutional_order_vs_critical_rupture": +0.65,
        },
        "immutable_axioms": {"anti_algorithmic_hegemony", "surveillance_prohibition"},
        "plastic_norms": {
            "algorithmic_transparency_audits": 0.70,
            "anti_monopoly_media_trusts": 0.55,
            "automation_displacement_levy": 0.45,
        },
        "color": "#ec4899",
    },
    "science_cosmos": {
        "display_name": "Technocratic / Scientific",
        "short_tag": "Science-Cosmos",
        "centroid_weights": {"science_cosmos_paradigms": 0.85, "general_intellectual": 0.15},
        "axis_offsets": {
            "commons_vs_enclosure": +0.10,
            "autonomy_vs_centralism": +0.32,
            "social_solidarity_vs_individualism": +0.12,
            "orthodoxy_vs_syncretism": +0.52,
            "precaution_vs_acceleration": +0.68,
            "institutional_order_vs_critical_rupture": -0.15,
        },
        "immutable_axioms": {"open_scientific_inquiry", "thermodynamic_accounting"},
        "plastic_norms": {
            "planetary_geoengineering_mandate": 0.65,
            "automated_telemetry_governance": 0.50,
            "deep_space_research_grants": 0.70,
        },
        "color": "#06b6d4",
    },
}

# Non-negotiable axiom incompatibilities enforced by Z3/SAT & python-constraint
INCOMPATIBLE_AXIOM_PAIRS: tuple[tuple[str, str], ...] = (
    ("anti_enclosure", "private_property_title"),
    ("ban_on_riba", "unrestricted_credit_enclosure"),
    ("non_commodification_of_nature", "frontier_extractivism"),
    ("surveillance_prohibition", "panoptic_command_state"),
    ("asymmetric_devolution", "unitary_imperial_command"),
)


# =============================================================================
# 2. Faction Data Model
# =============================================================================

@dataclass
class IdeologicalFaction:
    faction_id: str
    name: str
    tradition_key: str
    polity_id: int
    body_id: str
    seats: int
    support_share: float
    vec: np.ndarray
    founder_vec: np.ndarray
    axes: dict[str, float]
    founder_axes: dict[str, float]
    immutable_axioms: set[str] = field(default_factory=set)
    plastic_norms: dict[str, float] = field(default_factory=dict)
    plasticity: float = 0.045
    doctrinal_strain: float = 0.0
    parent_lineage: list[str] = field(default_factory=list)
    color: str = "#38bdf8"
    co_gov_partners: dict[str, int] = field(default_factory=dict)
    anchor_concept: dict[str, Any] | None = None

    @property
    def founder_drift(self) -> float:
        return float(max(0.0, 1.0 - cosine_similarity(self.vec, self.founder_vec)))

    @property
    def axis_drift(self) -> float:
        return round(structural_axis_distance(self.axes, self.founder_axes), 4)

    @property
    def orthodoxy_rigidity(self) -> float:
        """Maps orthodoxy_vs_syncretism (-1 orthodox, +1 syncretic) to rigidity in [0.1, 0.95]."""
        orth = -float(self.axes.get("orthodoxy_vs_syncretism", 0.0))
        return float(np.clip(0.50 + 0.40 * orth, 0.10, 0.95))

    def to_dict(self, prior_space: PriorEmbeddingSpace | None = None) -> dict[str, Any]:
        nearest = prior_space.nearest_traditions(self.vec, top_k=2) if prior_space else []
        return {
            "faction_id": self.faction_id,
            "name": self.name,
            "tradition_key": self.tradition_key,
            "polity_id": self.polity_id,
            "body_id": self.body_id,
            "seats": self.seats,
            "support_share": round(self.support_share, 3),
            "founder_drift": round(self.founder_drift, 4),
            "axis_drift": self.axis_drift,
            "doctrinal_strain": round(self.doctrinal_strain, 3),
            "orthodoxy_rigidity": round(self.orthodoxy_rigidity, 3),
            "axes": {k: round(v, 3) for k, v in self.axes.items()},
            "immutable_axioms": sorted(list(self.immutable_axioms)),
            "plastic_norms": {k: round(v, 3) for k, v in self.plastic_norms.items()},
            "nearest_centroids": nearest,
            "parent_lineage": list(self.parent_lineage),
            "color": self.color,
            "anchor_concept": self.anchor_concept,
        }


# =============================================================================
# 3. Formal Basic-Structure & Coalition Red-Line Verifier (Z3 / SymPy SAT)
# =============================================================================

def verify_basic_structure_sat(
    factions_in_coalition: list[IdeologicalFaction],
    locked_invariants: dict[str, tuple[str, float]],
) -> tuple[bool, str | None]:
    """
    Verifies via Z3 (or SymPy DPLL SAT) that a proposed governing coalition:
      1. Contains no mutually contradictory `immutable_axioms`.
      2. Violates none of the polity's locked basic-structure invariants
         established during prior Constitutional Moments.
    locked_invariants: axis_name -> ("<=" or ">=", threshold)
    """
    active_axioms: set[str] = set()
    for f in factions_in_coalition:
        active_axioms |= f.immutable_axioms

    axiom_conflicts: list[tuple[str, str]] = [
        (a, b) for a, b in INCOMPATIBLE_AXIOM_PAIRS if a in active_axioms and b in active_axioms
    ]

    # Check mean coalition structural axes against locked basic-structure invariants
    total_seats = sum(max(1, f.seats) for f in factions_in_coalition) or 1
    inv_violations: list[str] = []
    for ax_name, (op, bound) in locked_invariants.items():
        coal_val = sum(f.axes.get(ax_name, 0.0) * max(1, f.seats) for f in factions_in_coalition) / total_seats
        if op == "<=" and coal_val > bound + 0.25:
            inv_violations.append(f"{ax_name}={coal_val:+.2f} violates basic-structure <= {bound:+.2f}")
        elif op == ">=" and coal_val < bound - 0.25:
            inv_violations.append(f"{ax_name}={coal_val:+.2f} violates basic-structure >= {bound:+.2f}")

    has_ax_conflict = len(axiom_conflicts) > 0
    has_inv_conflict = len(inv_violations) > 0

    if _HAS_Z3:
        s = _z3.Solver()
        b_ax = _z3.Bool("axiom_conflict")
        b_inv = _z3.Bool("invariant_conflict")
        s.add(b_ax == has_ax_conflict)
        s.add(b_inv == has_inv_conflict)
        s.add(_z3.Not(b_ax))
        s.add(_z3.Not(b_inv))
        sat = s.check() == _z3.sat
    elif _HAS_SYMPY_SAT:
        b_ax, b_inv = symbols("b_ax b_inv")
        expr = And(
            b_ax if has_ax_conflict else Not(b_ax),
            b_inv if has_inv_conflict else Not(b_inv),
            Not(b_ax),
            Not(b_inv),
        )
        sat = bool(satisfiable(expr))
    else:
        sat = not (has_ax_conflict or has_inv_conflict)

    if not sat:
        if axiom_conflicts:
            a, b = axiom_conflicts[0]
            return False, f"Axiom contradiction: {a} vs. {b}"
        if inv_violations:
            return False, inv_violations[0]
    return True, None


# =============================================================================
# 4. Polity Coalition Solver (python-constraint + Semantic/Structural Affinity)
# =============================================================================

def compute_faction_affinity(fi: IdeologicalFaction, fj: IdeologicalFaction) -> float:
    """
    Two-tier affinity:
        A(f_i, f_j) = 0.65 * (v_i . v_j) - 0.18 * ||s_i - s_j||_2
    """
    sem_sim = cosine_similarity(fi.vec, fj.vec)
    ax_dist = structural_axis_distance(fi.axes, fj.axes)
    return float(0.65 * sem_sim - 0.18 * ax_dist)


def solve_ideological_coalition(
    factions: list[IdeologicalFaction],
    total_seats: int,
    psi: float,
    locked_invariants: dict[str, tuple[str, float]] | None = None,
    supermajority: bool = False,
) -> tuple[list[IdeologicalFaction], float, bool]:
    """
    Uses python-constraint to find the highest-cohesion governing coalition.
    Rising Turchin Political Stress (psi) lowers the affinity floor, permitting
    'strange bedfellows' coalitions during crises while respecting Z3/SAT red lines.
    Returns (winning_factions, cohesion_score, strange_bedfellows_flag).
    """
    if not factions:
        return [], 0.0, False

    invariants = locked_invariants or {}
    seat_threshold = int(np.ceil(total_seats * (0.66 if supermajority else 0.501)))

    # Normal times require affinity >= 0.22; severe crisis (psi -> 1.0) drops floor to -0.18
    min_affinity = max(-0.18, 0.24 - 0.42 * float(psi))

    prob = constraint.Problem()
    for f in factions:
        prob.addVariable(f.faction_id, [0, 1])

    f_ids = [f.faction_id for f in factions]
    seat_map = {f.faction_id: f.seats for f in factions}
    f_map = {f.faction_id: f for f in factions}

    def _seat_majority(*bits: int) -> bool:
        return sum(b * seat_map[fid] for b, fid in zip(bits, f_ids)) >= seat_threshold

    prob.addConstraint(_seat_majority, f_ids)

    for i in range(len(factions)):
        for j in range(i + 1, len(factions)):
            fi, fj = factions[i], factions[j]
            aff = compute_faction_affinity(fi, fj)
            axiom_clash = any(
                (a in fi.immutable_axioms and b in fj.immutable_axioms)
                or (b in fi.immutable_axioms and a in fj.immutable_axioms)
                for a, b in INCOMPATIBLE_AXIOM_PAIRS
            )
            if axiom_clash or aff < min_affinity:
                prob.addConstraint(
                    lambda x, y: not (x == 1 and y == 1),
                    (fi.faction_id, fj.faction_id),
                )

    solutions = prob.getSolutions()

    # Filter solutions through formal Z3/SAT basic-structure verifier
    valid_solutions: list[tuple[list[IdeologicalFaction], float]] = []
    for sol in solutions:
        members = [f_map[fid] for fid, bit in sol.items() if bit == 1]
        if not members:
            continue
        ok, _ = verify_basic_structure_sat(members, invariants)
        if not ok:
            continue
        if len(members) == 1:
            coh = 0.85
        else:
            affs = [
                compute_faction_affinity(members[a], members[b])
                for a in range(len(members))
                for b in range(a + 1, len(members))
            ]
            coh = float(sum(affs) / len(affs))
        # Prefer high cohesion and minimal unnecessary extra partners
        score = coh - 0.03 * len(members)
        valid_solutions.append((members, score))

    if not valid_solutions:
        # Emergency plurality caretaker fallback if parliament is deadlocked
        largest = max(factions, key=lambda f: f.seats)
        return [largest], 0.30, False

    best_members, best_score = max(valid_solutions, key=lambda item: item[1])
    distinct_traditions = {m.tradition_key for m in best_members}
    strange_bedfellows = (
        len(distinct_traditions) >= 2
        and psi >= 0.45
        and any(
            structural_axis_distance(best_members[a].founder_axes, best_members[b].founder_axes) > 0.95
            for a in range(len(best_members))
            for b in range(a + 1, len(best_members))
        )
    )
    return best_members, round(float(best_score), 3), strange_bedfellows


# =============================================================================
# 5. Master Drift–Coalition–Schism Engine
# =============================================================================

class IdeologyDynamicsEngine:
    """
    Manages ideological factions, material-driven semantic drift, CSP/SAT coalitions,
    doctrinal schisms, syncretic mergers, and basic-structure constitutional moments
    across all polities.
    """

    TOTAL_SEATS: int = 21

    def __init__(
        self,
        states: list[Any],
        prior_space: PriorEmbeddingSpace | None = None,
        seed: int = 42,
    ):
        self.prior: PriorEmbeddingSpace = prior_space or get_prior_space()
        self.rng = np.random.default_rng(seed + 303)
        self.lineage_graph = nx.DiGraph()

        # Precompute environmental attractor vectors in R^128
        self._env_attractors: dict[str, np.ndarray] = self._build_environmental_attractors()

        # Per-state factions, coalitions, and locked basic-structure invariants
        self.polity_factions: dict[int, list[IdeologicalFaction]] = {}
        self.polity_coalitions: dict[int, list[str]] = {}
        self._last_announced_coalition: dict[int, tuple[str, ...]] = {}
        self.polity_cohesion: dict[int, float] = {}
        self.strange_bedfellows_active: dict[int, bool] = {}
        self.basic_structure_invariants: dict[int, dict[str, tuple[str, float]]] = {}
        # Delta-threshold cache for per-state Z3/CSP coalition solving (eliminates redundant per-tick Z3 calls)
        self._coalition_cache_sig: dict[int, tuple[float, tuple[int, ...], int]] = {}

        self.schism_count: int = 0
        self.syncretism_count: int = 0
        self.constitutional_rupture_count: int = 0
        self.last_epoch_year: float = 0.0
        self._next_fid: int = 1

        self._init_polities(states)

    def _build_environmental_attractors(self) -> dict[str, np.ndarray]:
        p = self.prior
        v_ineq, _ = p.blend_traditions({"political_economy_inequality": 0.65, "postcolonial_decolonial": 0.35})
        v_lag, _ = p.blend_traditions({"postcolonial_decolonial": 0.70, "constitutional_law": 0.30})
        v_scarcity, _ = p.blend_traditions({"islamic_thought": 0.55, "postcolonial_decolonial": 0.45})
        v_surv, _ = p.blend_traditions({"critical_surveillance_tech": 0.80, "general_intellectual": 0.20})
        v_accel, _ = p.blend_traditions({"science_cosmos_paradigms": 0.70, "liberal_republican_statecraft": 0.30})
        return {
            "inequality": v_ineq,
            "light_lag": v_lag,
            "scarcity": v_scarcity,
            "surveillance": v_surv,
            "acceleration": v_accel,
        }

    def _spawn_faction(
        self,
        tradition_key: str,
        polity_id: int,
        seats: int,
        support_share: float,
        custom_name: str | None = None,
        custom_vec: np.ndarray | None = None,
        custom_axes: dict[str, float] | None = None,
        parents: list[str] | None = None,
        body_id: str = "homeworld",
    ) -> IdeologicalFaction:
        arch = TRADITION_ARCHETYPES[tradition_key]
        fid = f"fac_{self._next_fid}"
        self._next_fid += 1

        if custom_vec is not None and custom_axes is not None:
            vec = normalize_vec(custom_vec)
            axes = {k: float(np.clip(custom_axes.get(k, 0.0), -1.0, 1.0)) for k in CANONICAL_STRUCTURAL_AXES}
            _, _, c_meta = self.prior.sample_concept_near_tradition(self.rng, tradition_key)
        else:
            c_vec, axes = self.prior.blend_traditions(
                arch["centroid_weights"],
                axis_offsets=arch["axis_offsets"],
            )
            # Blend 72% tradition centroid + 28% real sampled corpus concept for authentic within-tradition diversity
            _, sample_vec, c_meta = self.prior.sample_concept_near_tradition(self.rng, tradition_key)
            vec = interpolate_vectors(c_vec, sample_vec, alpha=0.28)

        anchor = {
            "id": c_meta.get("id", ""),
            "source_file": c_meta.get("source_file", ""),
            "excerpt": str(c_meta.get("excerpt", ""))[:180],
        }

        fac = IdeologicalFaction(
            faction_id=fid,
            name=custom_name or arch["display_name"],
            tradition_key=tradition_key,
            polity_id=polity_id,
            body_id=body_id,
            seats=seats,
            support_share=support_share,
            vec=vec.copy(),
            founder_vec=vec.copy(),
            axes=dict(axes),
            founder_axes=dict(axes),
            immutable_axioms=set(arch["immutable_axioms"]),
            plastic_norms=dict(arch["plastic_norms"]),
            color=arch["color"],
            parent_lineage=list(parents or []),
            anchor_concept=anchor,
        )

        self.lineage_graph.add_node(
            fid,
            name=fac.name,
            tradition=tradition_key,
            polity_id=polity_id,
        )
        for p_id in fac.parent_lineage:
            if self.lineage_graph.has_node(p_id):
                self.lineage_graph.add_edge(p_id, fid, relation="derived")
        return fac

    def register_polity(self, state_obj: Any, parent_state_id: int | None = None) -> list[IdeologicalFaction]:
        """Initializes a 4-tradition ideological ecosystem for a newly sovereign off-world polity."""
        if state_obj.id in self.polity_factions:
            return self.polity_factions[state_obj.id]
        all_keys = list(TRADITION_ARCHETYPES.keys())
        # Off-world sovereign states skew slightly toward autonomy, science-cosmos, and decolonial/commons traditions
        preferred = ["postcolonial", "science_cosmos", "decolonial", "marxist", "islamic_maqasid", "liberal_republican", "critical_theory", "humanist"]
        pool = [k for k in preferred if k in all_keys] or all_keys
        chosen = list(self.rng.choice(pool, size=min(4, len(pool)), replace=False))
        raw_shares = self.rng.dirichlet(np.array([2.2, 1.8, 1.5, 1.2][:len(chosen)]))
        seats = self._allocate_seats(raw_shares, self.TOTAL_SEATS)
        factions = [self._spawn_faction(t_key, state_obj.id, st, float(sh)) for t_key, sh, st in zip(chosen, raw_shares, seats)]
        self.polity_factions[state_obj.id] = factions
        self.basic_structure_invariants[state_obj.id] = {}
        self._recompute_polity_coalition(state_obj, psi=float(getattr(state_obj, "instability", 0.15)))
        return factions

    def _init_polities(self, states: list[Any]) -> None:
        all_keys = list(TRADITION_ARCHETYPES.keys())
        # Give each of the 6 polities a distinct 4-tradition ideological ecosystem
        polity_presets = [
            ["liberal_republican", "islamic_maqasid", "marxist", "science_cosmos"],
            ["postcolonial", "decolonial", "islamic_maqasid", "humanist"],
            ["science_cosmos", "critical_theory", "liberal_republican", "marxist"],
            ["decolonial", "humanist", "postcolonial", "islamic_maqasid"],
            ["marxist", "critical_theory", "postcolonial", "science_cosmos"],
            ["islamic_maqasid", "liberal_republican", "decolonial", "critical_theory"],
        ]

        for idx, s in enumerate(states):
            chosen = polity_presets[idx % len(polity_presets)]
            raw_shares = self.rng.dirichlet(np.array([2.4, 1.9, 1.5, 1.2]))
            seats = self._allocate_seats(raw_shares, self.TOTAL_SEATS)

            factions: list[IdeologicalFaction] = []
            for t_key, sh, st in zip(chosen, raw_shares, seats):
                factions.append(self._spawn_faction(t_key, s.id, st, float(sh)))

            self.polity_factions[s.id] = factions
            self.basic_structure_invariants[s.id] = {}
            self._recompute_polity_coalition(s, psi=s.instability)

    @staticmethod
    def _allocate_seats(shares: np.ndarray | list[float], total_seats: int) -> list[int]:
        arr = np.maximum(0.01, np.asarray(shares, dtype=float))
        arr = arr / arr.sum()
        exact = arr * total_seats
        floored = np.maximum(1, np.floor(exact).astype(int))
        while int(floored.sum()) > total_seats:
            idx = int(np.argmax(floored))
            if floored[idx] > 1:
                floored[idx] -= 1
            else:
                break
        remainders = exact - floored
        while int(floored.sum()) < total_seats:
            idx = int(np.argmax(remainders))
            floored[idx] += 1
            remainders[idx] = -1.0
        return [int(x) for x in floored]

    def _recompute_polity_coalition(
        self,
        state_obj: Any,
        psi: float,
        supermajority: bool = False,
    ) -> tuple[list[IdeologicalFaction], bool]:
        factions = self.polity_factions[state_obj.id]
        invariants = self.basic_structure_invariants.get(state_obj.id, {})
        winners, cohesion, strange = solve_ideological_coalition(
            factions,
            total_seats=self.TOTAL_SEATS,
            psi=psi,
            locked_invariants=invariants,
            supermajority=supermajority,
        )
        win_ids = [f.faction_id for f in winners]
        self.polity_coalitions[state_obj.id] = win_ids
        self.polity_cohesion[state_obj.id] = cohesion
        self.strange_bedfellows_active[state_obj.id] = strange

        # Update co-governance counters for syncretic convergence
        for i in range(len(winners)):
            for j in range(i + 1, len(winners)):
                a_id, b_id = winners[i].faction_id, winners[j].faction_id
                winners[i].co_gov_partners[b_id] = winners[i].co_gov_partners.get(b_id, 0) + 1
                winners[j].co_gov_partners[a_id] = winners[j].co_gov_partners.get(a_id, 0) + 1

        # Couple winning coalition's structural axes back into StateFaction environmental_stance!
        if winners:
            w_seats = sum(max(1, f.seats) for f in winners)
            avg_precaution = sum(-f.axes["precaution_vs_acceleration"] * max(1, f.seats) for f in winners) / w_seats
            avg_commons = sum(-f.axes["commons_vs_enclosure"] * max(1, f.seats) for f in winners) / w_seats
            state_obj.environmental_stance = float(np.clip(0.55 * avg_precaution + 0.45 * avg_commons, -1.0, 1.0))

        return winners, strange

    def __getstate__(self) -> dict[str, Any]:
        st = self.__dict__.copy()
        st["prior"] = None
        return st

    def __setstate__(self, state: dict[str, Any]) -> None:
        self.__dict__.update(state)
        if self.prior is None:
            try:
                self.prior = get_prior_space()
            except Exception:
                self.prior = None

    def compute_material_pressures(
        self,
        state_obj: Any,
        atmosphere: Any,
        sdt_engine: Any,
        tech_engine: Any,
        light_lag_min: float = 0.0,
        celss_scarcity_override: float | None = None,
        r_minus_g_boost: float = 0.0,
        surveillance_boost: float = 0.0,
        macro_r_minus_g: float | None = None,
    ) -> dict[str, float]:
        """
        Extracts the 4 material pressure scalars in [0, 1]:
          1. r_minus_g          : endogenous capital-return minus growth spread (or E/E_base proxy)
          2. light_lag_isolation: normalized signal/transit latency tau
          3. celss_scarcity     : biospheric/life-support deficit (O2, H2O, habitability + off-world CELSS)
          4. surveillance_auto  : algorithmic computing/AI & off-world tele-robotic penetration
        """
        e_base = max(2.0, 0.0085 * float(getattr(sdt_engine, "N", 20.0)))
        if macro_r_minus_g is not None:
            r_minus_g = float(np.clip(0.32 + 2.8 * float(macro_r_minus_g) + float(r_minus_g_boost), 0.0, 1.0))
        else:
            elite_ratio = float(sdt_engine.E) / e_base
            wage = max(0.1, float(sdt_engine.W))
            r_minus_g = float(np.clip(0.30 * (elite_ratio / wage) - 0.22 + float(r_minus_g_boost), 0.0, 1.0))

        # Peripheral land / orbital nodes experience effective governance lag
        effective_lag = light_lag_min + (2.5 if "space_elev" in tech_engine.unlocked else 0.0)
        lag_iso = float(np.clip(effective_lag / 30.0, 0.0, 1.0))

        o2_deficit = max(0.0, (0.209 - float(atmosphere.oxygen)) / 0.209)
        h2o_deficit = max(0.0, (0.50 - float(atmosphere.water_liquid)) / 0.50)
        base_scarcity = float(
            np.clip(0.50 * (1.0 - float(atmosphere.habitability)) + 0.25 * o2_deficit + 0.25 * h2o_deficit, 0.0, 1.0)
        )
        if celss_scarcity_override is not None:
            celss_scarcity = float(np.clip(max(base_scarcity, float(celss_scarcity_override)), 0.0, 1.0))
        else:
            celss_scarcity = base_scarcity

        comp_techs = sum(
            1 for t in ("computers", "ai", "nanotech", "smart_matter", "robotic_isru") if t in tech_engine.unlocked
        )
        surveillance_auto = float(
            np.clip(0.20 * comp_techs + 0.15 * float(state_obj.development) + float(surveillance_boost), 0.0, 1.0)
        )

        return {
            "r_minus_g": round(r_minus_g, 4),
            "light_lag_isolation": round(lag_iso, 4),
            "celss_scarcity": round(celss_scarcity, 4),
            "surveillance_auto": round(surveillance_auto, 4),
        }

    def inject_paradigm_attractor(
        self,
        polity_id: int,
        attractor_vec: np.ndarray,
        axis_shifts: dict[str, float],
        pull_strength: float = 0.14,
    ) -> list[str]:
        """
        Called by GeniusAgent paradigm shifts to warp receptive factions in semantic space
        and shock rigid orthodoxies.
        """
        affected: list[str] = []
        for fac in self.polity_factions.get(polity_id, []):
            sim = cosine_similarity(fac.vec, attractor_vec)
            sync = float(fac.axes.get("orthodoxy_vs_syncretism", 0.0))
            if sim + 0.25 * sync >= 0.55:
                eff_pull = float(np.clip(pull_strength * (1.1 - 0.5 * fac.orthodoxy_rigidity), 0.02, 0.30))
                fac.vec = drift_vector(fac.vec, attractor_vec, step_rate=eff_pull)
                for ax, delta in axis_shifts.items():
                    if ax in fac.axes:
                        fac.axes[ax] = float(np.clip(fac.axes[ax] + eff_pull * delta, -1.0, 1.0))
                affected.append(fac.name)
            else:
                fac.doctrinal_strain = float(min(1.5, fac.doctrinal_strain + 0.18 * fac.orthodoxy_rigidity))
        return affected

    def step(
        self,
        dt: float,
        year: float,
        states: list[Any],
        atmosphere: Any,
        sdt_engine: Any,
        tech_engine: Any,
        kg: Any | None = None,
        institutions_mgr: Any | None = None,
        light_lag_by_state: dict[int, float] | None = None,
        celss_scarcity_by_state: dict[int, float] | None = None,
        r_minus_g_boost_by_state: dict[int, float] | None = None,
        surveillance_boost_by_state: dict[int, float] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Advances material-driven ideological drift every tick, and evaluates
        coalitions, schisms, syncretic mergers, and constitutional moments on
        epochal intervals (~every 4 simulation years).
        """
        events: list[dict[str, Any]] = []
        lag_map = light_lag_by_state or {}
        celss_map = celss_scarcity_by_state or {}
        rg_map = r_minus_g_boost_by_state or {}
        surv_map = surveillance_boost_by_state or {}

        # ------------------------------------------------------------------
        # Phase 1: Continuous Material-Driven Drift (Rigid Axioms vs Plastic Norms)
        # ------------------------------------------------------------------
        env_vecs_by_state = {}
        for s in states:
            pressures = self.compute_material_pressures(
                s,
                atmosphere,
                sdt_engine,
                tech_engine,
                light_lag_min=lag_map.get(s.id, 0.0),
                celss_scarcity_override=celss_map.get(s.id),
                r_minus_g_boost=rg_map.get(s.id, 0.0),
                surveillance_boost=surv_map.get(s.id, 0.0),
            )
            r_g = pressures["r_minus_g"]
            lag = pressures["light_lag_isolation"]
            scarcity = pressures["celss_scarcity"]
            surv = pressures["surveillance_auto"]

            # Build composite environmental pull vector
            env_vec = normalize_vec(
                (0.15 + r_g) * self._env_attractors["inequality"]
                + (0.05 + lag) * self._env_attractors["light_lag"]
                + (0.15 + scarcity) * self._env_attractors["scarcity"]
                + (0.08 + surv) * self._env_attractors["surveillance"]
            )
            env_vecs_by_state[s.id] = env_vec

            axis_nudges = {
                "commons_vs_enclosure": -0.45 * r_g - 0.25 * scarcity + 0.15 * float(s.development),
                "autonomy_vs_centralism": -0.60 * lag - 0.25 * surv + 0.15 * float(s.instability),
                "social_solidarity_vs_individualism": -0.40 * scarcity - 0.35 * r_g,
                "orthodoxy_vs_syncretism": +0.30 * lag + 0.20 * surv - 0.20 * float(s.instability),
                "precaution_vs_acceleration": -0.50 * scarcity + 0.35 * tech_engine.progress_fraction(),
                "institutional_order_vs_critical_rupture": +0.55 * r_g + 0.40 * float(s.instability) - 0.25,
            }

            for fac in self.polity_factions[s.id]:
                rigidity = fac.orthodoxy_rigidity
                eta = float(np.clip(fac.plasticity * (1.15 - 0.75 * rigidity) * dt * 0.35, 0.0, 0.12))

                # Plastic peripheral norms absorb pressure rapidly (2.5x plasticity)
                for norm_k in fac.plastic_norms:
                    nudge = (scarcity - 0.35) if "celss" in norm_k or "waqf" in norm_k else (r_g + surv - 0.30)
                    fac.plastic_norms[norm_k] = float(
                        np.clip(fac.plastic_norms[norm_k] + 2.5 * eta * nudge, -1.0, 1.0)
                    )

                # Semantic vector & 6 structural axes drift
                fac.vec = drift_vector(fac.vec, env_vec, step_rate=eta)
                for ax, delta in axis_nudges.items():
                    fac.axes[ax] = float(np.clip(fac.axes[ax] + eta * delta, -1.0, 1.0))

                # Rigid orthodoxies accumulate internal doctrinal strain when resisting high pressure
                total_pressure = 0.35 * r_g + 0.35 * scarcity + 0.30 * float(s.instability)
                strain_delta = (total_pressure * rigidity * 0.045 - 0.015 * (1.0 - rigidity)) * dt
                fac.doctrinal_strain = float(np.clip(fac.doctrinal_strain + strain_delta, 0.0, 1.5))

                # Dynamic popular support shift toward factions addressing active crises
                crisis_fit = 0.0
                if r_g > 0.35 and fac.axes["commons_vs_enclosure"] < -0.2:
                    crisis_fit += 0.025
                if scarcity > 0.45 and fac.axes["precaution_vs_acceleration"] < -0.15:
                    crisis_fit += 0.025
                if surv > 0.35 and "anti_algorithmic_hegemony" in fac.immutable_axioms:
                    crisis_fit += 0.020
                fac.support_share = float(max(0.04, fac.support_share + crisis_fit * dt * 0.2))

            # Renormalize support shares
            f_list = self.polity_factions[s.id]
            tot_sup = sum(f.support_share for f in f_list) or 1.0
            for f in f_list:
                f.support_share /= tot_sup

        # ------------------------------------------------------------------
        # Phase 2 & 3: Epochal Elections, Coalitions, Schisms & Syncretism
        # ------------------------------------------------------------------
        if year - self.last_epoch_year < 4.0:
            return events
        self.last_epoch_year = year

        for s in states:
            factions = self.polity_factions[s.id]
            psi = float(s.instability)

            # Reallocate seats from evolved popular support shares
            new_seats = self._allocate_seats([f.support_share for f in factions], self.TOTAL_SEATS)
            for f, st in zip(factions, new_seats):
                f.seats = st

            # A. Check Doctrinal Schism Trigger (max 6 factions per polity to keep CSP instantaneous)
            if len(factions) < 6:
                schism_cand = max(
                    factions,
                    key=lambda f: f.founder_drift + 0.14 * f.doctrinal_strain,
                )
                if (schism_cand.founder_drift > 0.075 or schism_cand.doctrinal_strain > 0.62) and psi > 0.32 and schism_cand.seats >= 4:
                    ev = self._execute_schism(s, schism_cand, year, env_vecs_by_state[s.id], kg)
                    events.append(ev)

            # B. Check Syncretic Merger Trigger
            if len(self.polity_factions[s.id]) >= 4:
                sync_ev = self._check_and_execute_syncretism(s, year, kg)
                if sync_ev:
                    events.append(sync_ev)

            # C. Solve Governing Coalition (cached python-constraint + Z3/SAT; re-solves only on delta threshold)
            is_const_moment = psi > 0.70
            seat_sig = tuple(f.seats for f in self.polity_factions[s.id])
            inv_count = len(self.basic_structure_invariants.get(s.id, {}))
            prev_cache = self._coalition_cache_sig.get(s.id)
            needs_solve = (
                prev_cache is None
                or abs(psi - prev_cache[0]) >= 0.04
                or seat_sig != prev_cache[1]
                or inv_count != prev_cache[2]
                or is_const_moment
                or s.id not in self.polity_coalitions
            )
            if needs_solve:
                winners, strange = self._recompute_polity_coalition(s, psi=psi, supermajority=is_const_moment)
                self._coalition_cache_sig[s.id] = (round(psi, 3), seat_sig, inv_count)
            else:
                w_ids = set(self.polity_coalitions.get(s.id, []))
                winners = [f for f in self.polity_factions[s.id] if f.faction_id in w_ids]
                strange = self.strange_bedfellows_active.get(s.id, False)

            coal_sig = tuple(sorted(f.faction_id for f in winners))
            if strange and coal_sig != self._last_announced_coalition.get(s.id):
                self._last_announced_coalition[s.id] = coal_sig
                names = " + ".join(f.name for f in winners)
                events.append({
                    "type": "coalition",
                    "severity": "major",
                    "state_id": s.id,
                    "state_name": s.name,
                    "causes": ["high_psi_crisis", "legislative_majority"],
                    "msg": f"Strange-Bedfellows Coalition in {s.name}! Crisis (PSI {psi:.2f}) united {names}.",
                })

            # D. Constitutional Moment (psi > 0.70): lock winning axes into Basic-Structure Invariants
            if is_const_moment and winners and self.rng.random() < 0.35:
                ev_cm = self._execute_constitutional_lock(s, winners, year, kg)
                events.append(ev_cm)

            # Sync dominant coalition & seats into InstitutionsManager if wired
            if institutions_mgr is not None and s.id in institutions_mgr.systems:
                self._sync_to_institutional_system(s, institutions_mgr.systems[s.id], winners)

        return events

    def _execute_schism(
        self,
        state_obj: Any,
        parent: IdeologicalFaction,
        year: float,
        env_vec: np.ndarray,
        kg: Any | None,
    ) -> dict[str, Any]:
        """Splits a strained/drifted faction into an Orthodox Wing and a Revisionist Wing."""
        self.schism_count += 1
        reform_seats = max(2, parent.seats // 2)
        orth_seats = max(1, parent.seats - reform_seats)
        reform_share = parent.support_share * 0.48
        parent.seats = orth_seats
        parent.support_share *= 0.52

        # Reformist wing adopts drifted vector pushed further toward material reality
        reform_vec = drift_vector(parent.vec, env_vec, step_rate=0.25)
        reform_axes = dict(parent.axes)
        reform_axes["orthodoxy_vs_syncretism"] = float(
            np.clip(reform_axes["orthodoxy_vs_syncretism"] + 0.35, -1.0, 1.0)
        )

        # Orthodox parent snaps back toward founder_vec with hardened orthodoxy
        parent.vec = interpolate_vectors(parent.founder_vec, parent.vec, alpha=0.25)
        parent.axes["orthodoxy_vs_syncretism"] = float(
            np.clip(parent.axes["orthodoxy_vs_syncretism"] - 0.30, -1.0, 1.0)
        )
        parent.doctrinal_strain *= 0.35

        short_tag = TRADITION_ARCHETYPES.get(parent.tradition_key, {}).get("short_tag", parent.name)
        base_reform_name = f"Neo-{short_tag} Reformists ({state_obj.name.split()[0]})"
        existing_names = {f.name for f in self.polity_factions[state_obj.id]}
        reform_name = base_reform_name
        wave = 2
        while reform_name in existing_names:
            reform_name = f"{base_reform_name} #{wave}"
            wave += 1
        child = self._spawn_faction(
            tradition_key=parent.tradition_key,
            polity_id=state_obj.id,
            seats=reform_seats,
            support_share=reform_share,
            custom_name=reform_name,
            custom_vec=reform_vec,
            custom_axes=reform_axes,
            parents=[parent.faction_id],
        )
        child.plastic_norms = dict(parent.plastic_norms)
        self.lineage_graph.edges[parent.faction_id, child.faction_id]["relation"] = "schismFrom"
        self.polity_factions[state_obj.id].append(child)

        # Retrieve top matching analogical concept from 21,000-chunk library
        top_concepts = self.prior.top_matching_concepts(child.vec, top_k=1)
        concept_ref = top_concepts[0] if top_concepts else None
        if concept_ref:
            child.anchor_concept = concept_ref

        if kg is not None:
            from engine.knowledge_graph import SIM
            c_uri = SIM[f"Faction_{child.faction_id}"]
            p_uri = SIM[f"Faction_{parent.faction_id}"]
            kg.graph.add((c_uri, RDF.type, SIM.IdeologicalMovement))
            kg.graph.add((c_uri, RDFS.label, Literal(child.name)))
            kg.graph.add((c_uri, SIM.schismFrom, p_uri))

        cite = f" [Corpus Anchor: {concept_ref['id']}]" if concept_ref else ""
        return {
            "type": "schism",
            "severity": "major",
            "state_id": state_obj.id,
            "state_name": state_obj.name,
            "causes": ["meme_pressure", "high_psi_crisis"],
            "msg": f"Doctrinal Schism in {state_obj.name}: {child.name} fractured from {parent.name}{cite}.",
        }

    def _check_and_execute_syncretism(
        self,
        state_obj: Any,
        year: float,
        kg: Any | None,
    ) -> dict[str, Any] | None:
        factions = self.polity_factions[state_obj.id]
        for i in range(len(factions)):
            for j in range(i + 1, len(factions)):
                fi, fj = factions[i], factions[j]
                if fi.tradition_key == fj.tradition_key:
                    continue
                co_epochs = fi.co_gov_partners.get(fj.faction_id, 0)
                if co_epochs < 2:
                    continue
                sim = cosine_similarity(fi.vec, fj.vec)
                ax_dist = structural_axis_distance(fi.axes, fj.axes)
                if sim >= 0.88 and ax_dist <= 0.65:
                    # Check no axiom red-line clash
                    clash = any(
                        (a in fi.immutable_axioms and b in fj.immutable_axioms)
                        or (b in fi.immutable_axioms and a in fj.immutable_axioms)
                        for a, b in INCOMPATIBLE_AXIOM_PAIRS
                    )
                    if clash:
                        continue

                    self.syncretism_count += 1
                    merged_vec = interpolate_vectors(fi.vec, fj.vec, alpha=0.5)
                    merged_axes = {
                        ax: round(0.5 * (fi.axes[ax] + fj.axes[ax]), 4)
                        for ax in CANONICAL_STRUCTURAL_AXES
                    }
                    merged_axes["orthodoxy_vs_syncretism"] = float(
                        np.clip(merged_axes["orthodoxy_vs_syncretism"] + 0.25, -1.0, 1.0)
                    )
                    t1 = TRADITION_ARCHETYPES.get(fi.tradition_key, {}).get("short_tag", fi.tradition_key)
                    t2 = TRADITION_ARCHETYPES.get(fj.tradition_key, {}).get("short_tag", fj.tradition_key)
                    syn_name = f"{t1}–{t2} Syncretic Synthesis"

                    syn_fac = self._spawn_faction(
                        tradition_key=fi.tradition_key,
                        polity_id=state_obj.id,
                        seats=fi.seats + fj.seats,
                        support_share=fi.support_share + fj.support_share,
                        custom_name=syn_name,
                        custom_vec=merged_vec,
                        custom_axes=merged_axes,
                        parents=[fi.faction_id, fj.faction_id],
                    )
                    syn_fac.immutable_axioms = set(fi.immutable_axioms) | set(fj.immutable_axioms)
                    syn_fac.plastic_norms = {**fi.plastic_norms, **fj.plastic_norms}

                    top_c = self.prior.top_matching_concepts(merged_vec, top_k=1)
                    if top_c:
                        syn_fac.anchor_concept = top_c[0]

                    for p_id in (fi.faction_id, fj.faction_id):
                        if self.lineage_graph.has_edge(p_id, syn_fac.faction_id):
                            self.lineage_graph.edges[p_id, syn_fac.faction_id]["relation"] = "syncretizedWith"

                    # Replace fi & fj with the syncretic synthesis
                    remaining = [f for f in factions if f.faction_id not in (fi.faction_id, fj.faction_id)]
                    remaining.append(syn_fac)
                    self.polity_factions[state_obj.id] = remaining

                    if kg is not None:
                        from engine.knowledge_graph import SIM
                        s_uri = SIM[f"Faction_{syn_fac.faction_id}"]
                        kg.graph.add((s_uri, RDF.type, SIM.SyncreticMovement))
                        kg.graph.add((s_uri, RDFS.label, Literal(syn_name)))
                        kg.graph.add((s_uri, SIM.syncretizedWith, SIM[f"Faction_{fi.faction_id}"]))
                        kg.graph.add((s_uri, SIM.syncretizedWith, SIM[f"Faction_{fj.faction_id}"]))

                    return {
                        "type": "syncretism",
                        "severity": "major",
                        "state_id": state_obj.id,
                        "state_name": state_obj.name,
                        "causes": ["diplomatic_alignment", "meme_pressure"],
                        "msg": f"Syncretic Synthesis in {state_obj.name}: {fi.name} and {fj.name} merged into {syn_name}!",
                    }
        return None

    def _execute_constitutional_lock(
        self,
        state_obj: Any,
        winners: list[IdeologicalFaction],
        year: float,
        kg: Any | None,
    ) -> dict[str, Any]:
        """Locks the dominant structural axes of a crisis convention into Z3/SAT basic-structure invariants."""
        self.constitutional_rupture_count += 1
        w_seats = sum(max(1, f.seats) for f in winners) or 1
        mean_axes = {
            ax: sum(f.axes[ax] * max(1, f.seats) for f in winners) / w_seats
            for ax in CANONICAL_STRUCTURAL_AXES
        }
        # Pick the 2 strongest structural commitments of the constituent coalition
        ranked = sorted(mean_axes.items(), key=lambda kv: abs(kv[1]), reverse=True)[:2]
        invariants: dict[str, tuple[str, float]] = {}
        clauses_desc: list[str] = []
        for ax_name, val in ranked:
            if val <= 0.0:
                bound = round(min(0.15, val + 0.20), 2)
                invariants[ax_name] = ("<=", bound)
                clauses_desc.append(f"{ax_name} <= {bound:+.2f}")
            else:
                bound = round(max(-0.15, val - 0.20), 2)
                invariants[ax_name] = (">=", bound)
                clauses_desc.append(f"{ax_name} >= {bound:+.2f}")

        self.basic_structure_invariants[state_obj.id] = invariants

        if kg is not None:
            from engine.knowledge_graph import SIM
            c_uri = SIM[f"BasicStructure_{state_obj.id}_{int(year)}"]
            kg.graph.add((c_uri, RDF.type, SIM.BasicStructureInvariant))
            kg.graph.add((c_uri, RDFS.label, Literal("; ".join(clauses_desc))))

        return {
            "type": "basic_structure",
            "severity": "critical",
            "state_id": state_obj.id,
            "state_name": state_obj.name,
            "causes": ["high_psi_crisis", "legislative_majority"],
            "msg": f"Basic-Structure Entrenchment in {state_obj.name}: Constituent Bloc locked {', '.join(clauses_desc)}.",
        }

    def _sync_to_institutional_system(
        self,
        state_obj: Any,
        inst_sys: Any,
        winners: list[IdeologicalFaction],
    ) -> None:
        """Synchronizes doctrinal faction seats strictly to StateInstitutionalSystem.total_seats."""
        factions = self.polity_factions.get(state_obj.id, [])
        target_tot = max(5, int(getattr(inst_sys, "total_seats", self.TOTAL_SEATS) or self.TOTAL_SEATS))
        if factions and sum(f.seats for f in factions) != target_tot:
            new_seats = self._allocate_seats([f.support_share for f in factions], target_tot)
            for f, st in zip(factions, new_seats):
                f.seats = st
        inst_sys.ideological_coalition_names = [f.name for f in winners]
        inst_sys.ideological_factions_count = len(factions)
        inst_sys.ideology_faction_seats = {f.name: int(f.seats) for f in factions}

    def update_hegemonic_articulation(
        self,
        psi_global: float,
        gini_global: float,
        cloud_rent_share: float = 0.0,
        mutual_toleration: float = 0.75,
        expansion_frontier: float = 0.0,
        imperial_extraction: float = 0.0,
    ) -> dict[str, Any]:
        """
        Batch 13C/14 Gramsci / Hall / Laclau hegemonic articulation + Materialist Ideology Drivers:
          - expansion_frontier: off-world colonies, mining footprint, & growth pull
          - imperial_extraction: active wars, Hornborg unequal exchange, & colonial tariffs
        """
        eq_chain = float(np.clip(0.20 + 0.50 * float(psi_global) + 0.30 * max(0.0, float(gini_global) - 0.30) + 0.20 * (1.0 - float(mutual_toleration)) + 0.18 * float(imperial_extraction), 0.0, 1.0))
        empty_sig = float(np.clip(eq_chain * (0.55 + 0.45 * (1.0 - float(mutual_toleration))), 0.0, 1.0))
        hypernudge = float(np.clip(float(cloud_rent_share) * 2.4, 0.0, 0.85))
        if psi_global >= 0.62 and eq_chain >= 0.65:
            mode = "populist_rupture"
        elif imperial_extraction >= 0.45:
            mode = "imperial_hegemony"
        elif psi_global >= 0.42:
            mode = "passive_revolution"
        elif gini_global >= 0.45 and mutual_toleration >= 0.50:
            mode = "transformism"
        else:
            mode = "war_of_position"
        self.articulation_13c = {
            "hegemony_mode": mode,
            "equivalential_chain_strength": round(eq_chain, 3),
            "empty_signifier_salience": round(empty_sig, 3),
            "algorithmic_hypernudge_bypass": round(hypernudge, 3),
            "expansion_frontier": round(float(np.clip(expansion_frontier, 0.0, 1.0)), 3),
            "imperial_extraction": round(float(np.clip(imperial_extraction, 0.0, 1.0)), 3),
        }
        return self.articulation_13c

    def get_polity_vec(self, state_id: int) -> list[float] | None:
        """Returns seat-weighted ideological vector in R^128 as a plain Python list (no numpy ref)."""
        f_list = self.polity_factions.get(state_id, [])
        if not f_list:
            return None
        w_tot = sum(max(1, f.seats) for f in f_list) or 1
        acc = np.zeros_like(f_list[0].vec, dtype=np.float64)
        for f in f_list:
            acc += f.vec * (max(1, f.seats) / w_tot)
        nrm = float(np.linalg.norm(acc))
        if nrm > 1e-8:
            acc /= nrm
        return [round(float(x), 6) for x in acc]

    def get_polity_coalition_axes(self, state_id: int) -> dict[str, float]:
        """Returns seat-weighted 6 structural axes of the polity's governing coalition (or full polity)."""
        f_list = self.polity_factions.get(state_id, [])
        if not f_list:
            return {ax: 0.0 for ax in STRUCTURAL_AXES_KEYS} if "STRUCTURAL_AXES_KEYS" in globals() else {}
        coal_ids = set(self.polity_coalitions.get(state_id, []))
        grp = [f for f in f_list if f.faction_id in coal_ids] or f_list
        w_tot = sum(max(1, f.seats) for f in grp) or 1
        axes_keys = list(grp[0].axes.keys())
        return {
            ax: round(float(sum(f.axes.get(ax, 0.0) * (max(1, f.seats) / w_tot) for f in grp)), 4)
            for ax in axes_keys
        }

    def compute_overton_windows(
        self,
        states: list[Any],
        psi_global: float = 0.1,
        overshoot_sev: float = 0.0,
        flood_evac_share: float = 0.0,
        habitability: float = 0.5,
        one_party_by_state: dict[int, bool] | None = None,
        genius_boost: float = 0.0,
        dt: float = 1.0,
    ) -> dict[int, dict[str, dict[str, float]]]:
        """
        Single owner of 6-axis Overton Windows derived directly from existing Ideology factions
        with climate/flood/overshoot shifts (Batch 14B Section 2.3).
        """
        if not hasattr(self, "overton_windows"):
            self.overton_windows = {}
        op_map = one_party_by_state or {}
        art_mode = str((getattr(self, "articulation_13c", {}) or {}).get("hegemony_mode", "war_of_position"))
        pop_rupture = 1.0 if art_mode == "populist_rupture" else 0.0
        climate_mag = 0.45 * float(overshoot_sev) + 0.35 * float(flood_evac_share) + 0.20 * max(0.0, 1.0 - float(habitability))
        alpha_ov = min(1.0, max(0.05, float(dt) / 8.0))

        # Direction of ecological shift: pushes toward commons, solidarity, precaution under climate stress
        delta_signs = {
            "commons_vs_enclosure": -0.60,
            "autonomy_vs_centralism": +0.15,
            "social_solidarity_vs_individualism": -0.45,
            "orthodoxy_vs_syncretism": +0.25,
            "precaution_vs_acceleration": -0.70,
            "institutional_order_vs_critical_rupture": +0.30,
        }

        for s in states:
            f_list = self.polity_factions.get(s.id, [])
            if not f_list:
                continue
            w_tot = sum(max(1, f.seats) for f in f_list) or 1
            axes_keys = list(f_list[0].axes.keys())
            prev_win = self.overton_windows.get(s.id, {})
            avg_orth = float(sum(f.orthodoxy_rigidity * (max(1, f.seats) / w_tot) for f in f_list))
            is_one_party = 1.0 if op_map.get(s.id, False) else 0.0
            psi_s = float(getattr(s, "instability", psi_global))
            base_w = 0.22 + 0.22 * min(1.0, psi_s) + 0.14 * pop_rupture + 0.08 * min(1.0, genius_boost) + 0.18 * float(overshoot_sev) - 0.10 * is_one_party - 0.12 * avg_orth
            half_w = float(np.clip(base_w, 0.08, 0.85))
            cur_win = {}
            for ax in axes_keys:
                raw_c = float(sum(f.axes.get(ax, 0.0) * (max(1, f.seats) / w_tot) for f in f_list))
                prev_c = float((prev_win.get(ax) or {}).get("center", raw_c))
                ema_c = (1.0 - alpha_ov) * prev_c + alpha_ov * raw_c
                clim_shift = delta_signs.get(ax, 0.0) * climate_mag * 0.25
                center = float(np.clip(ema_c + clim_shift, -1.0, 1.0))
                lo = float(np.clip(center - half_w, -1.0, 0.92))
                hi = float(np.clip(center + half_w, max(lo + 0.08, -0.92), 1.0))
                cur_win[ax] = {
                    "center": round(center, 3),
                    "width": round(half_w, 3),
                    "lo": round(lo, 3),
                    "hi": round(hi, 3),
                }
            self.overton_windows[s.id] = cur_win
        return self.overton_windows

    def get_polity_overton(self, state_id: int) -> dict[str, dict[str, float]]:
        return dict((getattr(self, "overton_windows", {}) or {}).get(state_id, {}))

    def summary_dict(self) -> dict[str, Any]:
        polity_summaries: dict[str, Any] = {}
        for pid, f_list in self.polity_factions.items():
            # Sync full seat dict if needed
            polity_summaries[str(pid)] = {
                "coalition_ids": self.polity_coalitions.get(pid, []),
                "coalition_names": [
                    f.name for f in f_list if f.faction_id in self.polity_coalitions.get(pid, [])
                ],
                "cohesion": self.polity_cohesion.get(pid, 0.0),
                "strange_bedfellows": self.strange_bedfellows_active.get(pid, False),
                "basic_structure_invariants": {
                    k: f"{op} {val:+.2f}"
                    for k, (op, val) in self.basic_structure_invariants.get(pid, {}).items()
                },
                "factions": [f.to_dict(self.prior) for f in f_list],
                "overton_window": self.get_polity_overton(pid),
            }

        genealogy_edges = [
            {"from": u, "to": v, "relation": d.get("relation", "derived")}
            for u, v, d in self.lineage_graph.edges(data=True)
        ]

        return {
            "active_run_tag": self.prior.active_run_tag,
            "schism_count": self.schism_count,
            "syncretism_count": self.syncretism_count,
            "constitutional_rupture_count": self.constitutional_rupture_count,
            "lineage_node_count": self.lineage_graph.number_of_nodes(),
            "lineage_edges": genealogy_edges[-40:],
            "articulation_13c": getattr(self, "articulation_13c", {
                "hegemony_mode": "war_of_position",
                "equivalential_chain_strength": 0.20,
                "empty_signifier_salience": 0.12,
                "algorithmic_hypernudge_bypass": 0.0,
            }),
            "polities": polity_summaries,
        }
