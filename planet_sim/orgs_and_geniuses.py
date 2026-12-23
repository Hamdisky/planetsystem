"""
planet_sim/orgs_and_geniuses.py
Multi-Scale Organizations & Paradigm-Shifting Kuhnian Genius Agents
(100% Torch-Free, Zero-LLM).

Features:
  1. Nested Organizations scaling across:
       `sub_planetary` -> `planetary` -> `orbital` -> `interplanetary`
     with 5 institutional archetypes:
       - religious_order      (Maqasid / Waqf / Sacred Orders)
       - capitalist_syndicate (Chartered Extractive & Orbital Syndicates)
       - imperial_hegemon     (Hegemonic & Tributary Directorates)
       - commons_league       (Decolonial, Socialist & Bioregional Leagues)
       - epistemic_academy    (Systems, Cosmological & Technocratic Academies)
  2. Branch-to-HQ ideological drift, superlinear coordination load, light-lag
     governance decay (tau), and autonomous branch secession/schism.
  3. Paradigm-Shifting `GeniusAgent`s bridging distant `prior_embeddings`
     centroids + novel corpus concepts, injecting new semantic attractors,
     unlocking institutional rule mechanisms, provoking orthodoxy backlash,
     and founding persistent Schools of Thought in `rdflib` and `networkx`.
"""

from __future__ import annotations

import re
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
    )

init_refinement_repos()

import networkx as nx
from rdflib import Literal
from rdflib.namespace import RDF, RDFS


SCALES: tuple[str, ...] = ("sub_planetary", "planetary", "orbital", "interplanetary")

ORG_ARCHETYPES: dict[str, dict[str, Any]] = {
    "religious_order": {
        "label": "Religious / Endowment Trust",
        "tradition_weights": {"islamic_thought": 0.80, "general_intellectual": 0.20},
        "axis_profile": {
            "commons_vs_enclosure": -0.55,
            "autonomy_vs_centralism": -0.20,
            "social_solidarity_vs_individualism": -0.65,
            "orthodoxy_vs_syncretism": -0.58,
            "precaution_vs_acceleration": -0.30,
            "institutional_order_vs_critical_rupture": -0.25,
        },
        "name_templates": [
            "Municipal Waqf Board",
            "Trans-Meridian Endowment Trust",
            "Regional Charitable Foundation",
            "Interfaith Stewardship Council",
        ],
    },
    "capitalist_syndicate": {
        "label": "Chartered Corporation",
        "tradition_weights": {"liberal_republican_statecraft": 0.75, "science_cosmos_paradigms": 0.25},
        "axis_profile": {
            "commons_vs_enclosure": +0.78,
            "autonomy_vs_centralism": +0.30,
            "social_solidarity_vs_individualism": +0.72,
            "orthodoxy_vs_syncretism": +0.15,
            "precaution_vs_acceleration": +0.75,
            "institutional_order_vs_critical_rupture": -0.35,
        },
        "name_templates": [
            "Helios Mining Corporation",
            "Aegis Resource Development Co.",
            "Orbital Freight Holdings",
            "Venture & Industrial Group",
        ],
    },
    "imperial_hegemon": {
        "label": "State / Colonial Authority",
        "tradition_weights": {"constitutional_law": 0.65, "liberal_republican_statecraft": 0.35},
        "axis_profile": {
            "commons_vs_enclosure": +0.35,
            "autonomy_vs_centralism": +0.82,
            "social_solidarity_vs_individualism": +0.10,
            "orthodoxy_vs_syncretism": -0.45,
            "precaution_vs_acceleration": +0.42,
            "institutional_order_vs_critical_rupture": -0.78,
        },
        "name_templates": [
            "Colonial Administration Board",
            "Maritime & Trade Authority",
            "Ministry of Outer Territories",
            "Customs & Transit Directorate",
        ],
    },
    "commons_league": {
        "label": "Cooperative / Commons League",
        "tradition_weights": {"postcolonial_decolonial": 0.55, "political_economy_inequality": 0.45},
        "axis_profile": {
            "commons_vs_enclosure": -0.80,
            "autonomy_vs_centralism": -0.75,
            "social_solidarity_vs_individualism": -0.78,
            "orthodoxy_vs_syncretism": +0.45,
            "precaution_vs_acceleration": -0.55,
            "institutional_order_vs_critical_rupture": +0.72,
        },
        "name_templates": [
            "Plurinational Federation of Free Commons",
            "Anti-Enclosure Workers & Bioregional League",
            "Archipelago Decolonial Solidarity Network",
            "Council of Unalienated Waters & Air",
        ],
    },
    "epistemic_academy": {
        "label": "Research Institute / Academy",
        "tradition_weights": {"science_cosmos_paradigms": 0.70, "critical_surveillance_tech": 0.30},
        "axis_profile": {
            "commons_vs_enclosure": -0.15,
            "autonomy_vs_centralism": -0.05,
            "social_solidarity_vs_individualism": -0.10,
            "orthodoxy_vs_syncretism": +0.62,
            "precaution_vs_acceleration": +0.45,
            "institutional_order_vs_critical_rupture": +0.18,
        },
        "name_templates": [
            "Collegium of Planetary Cybernetics",
            "Lyceum of Thermodynamic & Legal Synthesis",
            "Observatory of Closed-Loop Ecology",
            "Institute for Reflexive Governance",
        ],
    },
}

GENIUS_DOMAINS: dict[str, dict[str, Any]] = {
    "constitutional_jurist": {
        "title": "Constitutional Jurist",
        "bridge_pair": ("constitutional_law", "postcolonial_decolonial"),
        "mechanism_id": "plurinational_co_sovereignty",
        "mechanism_statute": {
            "kind": "power",
            "subject": "settlement",
            "action_tags": ["constitutional", "devolution"],
            "effect": {"development_mult": +0.09, "pop_growth_mult": +0.06},
            "statute_code": "STAT-GEN-PLURI",
            "source_text": "Plurinational Co-Sovereignty Charter: Asymmetric autonomy and shared constituent jurisdiction.",
            "formula_desc": "development_mult += 0.09; pop_growth_mult += 0.06",
        },
        "axis_shifts": {"autonomy_vs_centralism": -0.55, "institutional_order_vs_critical_rupture": +0.25},
        "treatise_prefix": "Prolegomena to Plurinational Jurisprudence",
    },
    "theologian_mystic": {
        "title": "Theologian-Mystic & Ethicist",
        "bridge_pair": ("islamic_thought", "science_cosmos_paradigms"),
        "mechanism_id": "non_usurious_waqf_credit",
        "mechanism_statute": {
            "kind": "duty",
            "subject": "state",
            "action_tags": ["taxation", "waqf_commons"],
            "effect": {"welfare_min": +0.14, "elite_accum_mult": -0.12, "env_cap_gh": -0.15},
            "statute_code": "STAT-GEN-WAQF",
            "source_text": "Cosmic Waqf & Anti-Riba Endowment Act: Life-support commons held in perpetual non-usurious trust.",
            "formula_desc": "welfare_min += 0.14; elite_accum_mult -= 0.12; env_cap_gh -= 0.15",
        },
        "axis_shifts": {"commons_vs_enclosure": -0.60, "social_solidarity_vs_individualism": -0.50},
        "treatise_prefix": "Epistle on Cosmic Amanah & Closed-Loop Being",
    },
    "political_economist": {
        "title": "Political Economist",
        "bridge_pair": ("political_economy_inequality", "critical_surveillance_tech"),
        "mechanism_id": "algorithmic_commons_dividend",
        "mechanism_statute": {
            "kind": "right",
            "subject": "inquiry",
            "action_tags": ["redistribution", "automation"],
            "effect": {"research_mult": +0.15, "tax_max": +0.18, "elite_accum_mult": -0.10},
            "statute_code": "STAT-GEN-ALGOCOM",
            "source_text": "Algorithmic Commons & Automation Dividend Statute: Socializes rents from autonomous telemetry.",
            "formula_desc": "research_mult += 0.15; tax_max += 0.18; elite_accum_mult -= 0.10",
        },
        "axis_shifts": {"commons_vs_enclosure": -0.55, "institutional_order_vs_critical_rupture": +0.45},
        "treatise_prefix": "Critique of Automated Rent & Orbital Accumulation",
    },
    "systems_scientist": {
        "title": "Systems & Biosphere Scientist",
        "bridge_pair": ("science_cosmos_paradigms", "postcolonial_decolonial"),
        "mechanism_id": "negative_entropy_celss_accounting",
        "mechanism_statute": {
            "kind": "prohibition",
            "subject": "emissions",
            "action_tags": ["terraform_gh", "celss"],
            "effect": {"env_cap_gh": -0.20, "env_cap_ox": +0.15, "research_mult": +0.18},
            "statute_code": "STAT-GEN-EXERGY",
            "source_text": "Exergy & Negative-Entropy Biosphere Protocol: Mandates closed-loop thermodynamic reciprocity.",
            "formula_desc": "env_cap_gh -= 0.20; env_cap_ox += 0.15; research_mult += 0.18",
        },
        "axis_shifts": {"precaution_vs_acceleration": -0.40, "orthodoxy_vs_syncretism": +0.50},
        "treatise_prefix": "Principia Cybernetica of Planetary Homeostasis",
    },
    "macroeconomist": {
        "title": "Monetary & Trade Economist",
        "bridge_pair": ("political_economy_inequality", "liberal_republican_statecraft"),
        "mechanism_id": "comparative_advantage_clearing_union",
        "mechanism_statute": {
            "kind": "power",
            "subject": "settlement",
            "action_tags": ["monetary_policy", "trade"],
            "effect": {"development_mult": +0.14, "research_mult": +0.10},
            "statute_code": "STAT-GEN-CLEARING",
            "source_text": "Inter-Settlement Clearing & Taylor Stabilization Act: Institutionalizes price-driven comparative-advantage trade.",
            "formula_desc": "development_mult += 0.14; research_mult += 0.10",
        },
        "axis_shifts": {"commons_vs_enclosure": +0.12, "orthodoxy_vs_syncretism": +0.35},
        "treatise_prefix": "General Theory of Multi-Settlement Equilibrium & Credit",
    },
    "natural_philosopher": {
        "title": "Mathematical & Natural Physicist",
        "bridge_pair": ("science_cosmos_paradigms", "general_intellectual"),
        "mechanism_id": "unified_thermodynamic_metrology",
        "mechanism_statute": {
            "kind": "right",
            "subject": "inquiry",
            "action_tags": ["research", "science"],
            "effect": {"research_mult": +0.22},
            "statute_code": "STAT-GEN-METRO",
            "source_text": "Open Metrology & Fundamental Physics Charter: Accelerates variety-expanding discoveries across settlements.",
            "formula_desc": "research_mult += 0.22",
        },
        "axis_shifts": {"precaution_vs_acceleration": +0.35, "orthodoxy_vs_syncretism": +0.42},
        "treatise_prefix": "Foundations of Interplanetary Mechanics & Variety",
    },
    "cultural_aesthetic": {
        "title": "Cultural & Literary Polymath",
        "bridge_pair": ("general_intellectual", "postcolonial_decolonial"),
        "mechanism_id": "civic_cultural_commons",
        "mechanism_statute": {
            "kind": "right",
            "subject": "state",
            "action_tags": ["culture", "education"],
            "effect": {"welfare_min": +0.08, "pop_growth_mult": +0.05},
            "statute_code": "STAT-GEN-CULT",
            "source_text": "Civic Arts & Pluralist Letters Endowment: Sustains cross-settlement cohesion and civic education.",
            "formula_desc": "welfare_min += 0.08; pop_growth_mult += 0.05",
        },
        "axis_shifts": {"social_solidarity_vs_individualism": -0.35, "orthodoxy_vs_syncretism": +0.55},
        "treatise_prefix": "Poetics of the Plural Worlds",
    },
}

GENIUS_FIRST_NAMES: tuple[str, ...] = (
    "Ibn Khaldun-Nova", "Soraya", "Tariq", "Amina", "Kazuo", "Leila",
    "Cassian", "Noor", "Amartya", "Frantz-Vega", "Hypatia", "Zayd",
)
GENIUS_SURNAMES: tuple[str, ...] = (
    "al-Biruni", "Chakrabarty", "Luxemburg", "al-Ghazali", "Quijano",
    "Prigogine", "Ostrom", "Shariati", "Bourdieu", "Vernadsky",
)


# =============================================================================
# 1. Multi-Scale Organization Model
# =============================================================================

@dataclass
class Organization:
    org_id: str
    name: str
    archetype: str
    scale: str
    hq_state_id: int
    hq_body_id: str
    presence_states: set[int]
    presence_bodies: set[str]
    vec: np.ndarray
    founder_vec: np.ndarray
    axes: dict[str, float]
    branch_vectors: dict[str, np.ndarray] = field(default_factory=dict)
    branch_light_lag_min: dict[str, float] = field(default_factory=dict)
    capital: float = 2.0
    legitimacy: float = 0.62
    cohesion: float = 0.84
    adopted_paradigms: list[str] = field(default_factory=list)
    parent_org_id: str | None = None

    @property
    def max_light_lag_min(self) -> float:
        if not self.branch_light_lag_min:
            return 0.0
        return float(max(self.branch_light_lag_min.values()))

    @property
    def worst_branch_similarity(self) -> float:
        if not self.branch_vectors:
            return 1.0
        return float(min(cosine_similarity(bv, self.vec) for bv in self.branch_vectors.values()))

    def promote_scale_if_eligible(self, orbital_unlocked: bool, interplanetary_unlocked: bool) -> str | None:
        """Evaluates promotion along sub_planetary -> planetary -> orbital -> interplanetary."""
        if self.scale == "sub_planetary":
            if self.capital >= 5.0 and self.legitimacy >= 0.52 and len(self.presence_states) >= 2:
                self.scale = "planetary"
                return "planetary"
        elif self.scale == "planetary":
            if orbital_unlocked and self.capital >= 16.0 and self.cohesion >= 0.45:
                self.scale = "orbital"
                self.presence_bodies.add("low_orbit_ring")
                self.branch_vectors["body:low_orbit_ring"] = self.vec.copy()
                self.branch_light_lag_min["body:low_orbit_ring"] = 0.05
                return "orbital"
        elif self.scale == "orbital":
            if interplanetary_unlocked and self.capital >= 34.0 and len(self.presence_bodies) >= 2:
                self.scale = "interplanetary"
                self.presence_bodies.add("cislunar_depot")
                self.presence_bodies.add("belt_transfer_hub")
                self.branch_vectors["body:cislunar_depot"] = self.vec.copy()
                self.branch_light_lag_min["body:cislunar_depot"] = 1.35
                self.branch_vectors["body:belt_transfer_hub"] = self.vec.copy()
                self.branch_light_lag_min["body:belt_transfer_hub"] = 16.5
                return "interplanetary"
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "name": self.name,
            "archetype": self.archetype,
            "archetype_label": ORG_ARCHETYPES.get(self.archetype, {}).get("label", self.archetype),
            "scale": self.scale,
            "hq_state_id": self.hq_state_id,
            "hq_body_id": self.hq_body_id,
            "presence_states": sorted(list(self.presence_states)),
            "presence_bodies": sorted(list(self.presence_bodies)),
            "capital": round(self.capital, 2),
            "legitimacy": round(self.legitimacy, 3),
            "cohesion": round(self.cohesion, 3),
            "max_light_lag_min": round(self.max_light_lag_min, 2),
            "worst_branch_similarity": round(self.worst_branch_similarity, 4),
            "founder_drift": round(float(max(0.0, 1.0 - cosine_similarity(self.vec, self.founder_vec))), 4),
            "axes": {k: round(v, 3) for k, v in self.axes.items()},
            "adopted_paradigms": list(self.adopted_paradigms),
            "parent_org_id": self.parent_org_id,
        }


# =============================================================================
# 2. Paradigm-Shifting Genius Agent & Persistent School of Thought
# =============================================================================

@dataclass
class GeniusAgent:
    agent_id: str
    name: str
    state_id: int
    body_id: str
    domain: str
    treatise_title: str
    vec: np.ndarray
    axis_shifts: dict[str, float]
    breakthrough_power: float
    corpus_inspiration: dict[str, Any]
    age: float = 27.0
    lifespan: float = 79.0
    active: bool = True
    breakthrough_triggered: bool = False
    breakthrough_year: float | None = None
    unlocked_mechanism: str | None = None
    disciples_orgs: list[str] = field(default_factory=list)
    resisted_orgs: list[str] = field(default_factory=list)
    work_content: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wc = dict(self.work_content) if self.work_content else {}
        if not wc:
            insp = self.corpus_inspiration or {}
            wc = {
                "thesis": str(insp.get("excerpt", ""))[:260],
                "corpus_source": str(insp.get("source_file", "")),
                "axis_shifts": {k: round(float(v), 2) for k, v in (self.axis_shifts or {}).items()},
                "mechanism": self.unlocked_mechanism or "",
                "world_effect": f"Shifts {', '.join(k.split('_')[0] for k in (self.axis_shifts or {}).keys())}" if self.axis_shifts else "Epistemic synthesis",
            }
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "state_id": self.state_id,
            "body_id": self.body_id,
            "domain": self.domain,
            "domain_title": GENIUS_DOMAINS.get(self.domain, {}).get("title", self.domain),
            "treatise_title": self.treatise_title,
            "age": round(self.age, 1),
            "active": self.active,
            "breakthrough_power": round(self.breakthrough_power, 3),
            "breakthrough_triggered": self.breakthrough_triggered,
            "breakthrough_year": self.breakthrough_year,
            "unlocked_mechanism": self.unlocked_mechanism,
            "disciples_orgs": list(self.disciples_orgs),
            "resisted_orgs": list(self.resisted_orgs),
            "corpus_inspiration": self.corpus_inspiration,
            "work_content": wc,
        }


@dataclass
class SchoolOfThought:
    school_id: str
    name: str
    founder_genius_id: str
    founder_name: str
    domain: str
    founded_year: float
    vec: np.ndarray
    orthodox_vec: np.ndarray
    revisionist_vec: np.ndarray
    adherent_orgs: set[str] = field(default_factory=set)
    unlocked_mechanism: str = ""

    def to_dict(self) -> dict[str, Any]:
        divergence = float(max(0.0, 1.0 - cosine_similarity(self.orthodox_vec, self.revisionist_vec)))
        return {
            "school_id": self.school_id,
            "name": self.name,
            "founder_genius_id": self.founder_genius_id,
            "founder_name": self.founder_name,
            "domain": self.domain,
            "founded_year": round(self.founded_year, 1),
            "adherent_count": len(self.adherent_orgs),
            "adherent_orgs": sorted(list(self.adherent_orgs)),
            "internal_branch_divergence": round(divergence, 4),
            "unlocked_mechanism": self.unlocked_mechanism,
        }


def synthesize_genius_vector(
    rng: np.random.Generator,
    prior_space: PriorEmbeddingSpace,
    tradition_a: str,
    tradition_b: str,
) -> tuple[np.ndarray, dict[str, Any]]:
    """
    Synthesizes a paradigm-shifting vector by bridging two distinct tradition
    centroids plus a novel concept sampled from the 21,000-chunk library.
    """
    c_a = prior_space.get_tradition_centroid(tradition_a)
    c_b = prior_space.get_tradition_centroid(tradition_b)
    _, novel_vec, c_meta = prior_space.sample_concept_near_tradition(rng, tradition_b)

    alpha = float(rng.uniform(0.32, 0.52))
    raw = alpha * c_a + (0.74 - alpha) * c_b + 0.26 * novel_vec
    inspiration = {
        "id": c_meta.get("id", ""),
        "source_file": c_meta.get("source_file", ""),
        "excerpt": str(c_meta.get("excerpt", ""))[:180],
    }
    return normalize_vec(raw), inspiration


# =============================================================================
# 3. Master Organizations & Geniuses Engine
# =============================================================================

class OrgsAndGeniusesEngine:
    """
    Manages multi-scale organizations, branch-to-HQ light-lag drift, scale promotion,
    organizational schisms, Kuhnian genius emergence, and enduring Schools of Thought.
    """

    MAX_ORGS: int = 18
    MAX_ACTIVE_GENIUSES: int = 6

    def __init__(
        self,
        states: list[Any],
        prior_space: PriorEmbeddingSpace | None = None,
        seed: int = 42,
    ):
        self.prior: PriorEmbeddingSpace = prior_space or get_prior_space()
        self.rng = np.random.default_rng(seed + 808)

        self.org_graph = nx.DiGraph()
        self.intellectual_graph = nx.DiGraph()

        self.organizations: dict[str, Organization] = {}
        self.geniuses: dict[str, GeniusAgent] = {}
        self.schools: dict[str, SchoolOfThought] = {}
        self.unlocked_mechanisms: set[str] = set()

        self._next_org_num: int = 1
        self._next_genius_num: int = 1
        self._last_spawn_check_year: float = 0.0

        self._seed_initial_organizations(states)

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

    def register_paradigm_justice(
        self,
        justice: dict[str, Any],
        state_obj: Any,
        year: float,
        ruling_excerpt: str = "",
        corpus_source: str = "",
    ) -> dict[str, Any] | None:
        """
        Promotes a notable paradigm-shifting Apex Court Justice into the Geniuses window
        (deduplicated by justice_id so a justice never spawns duplicate GeniusAgent rows).
        """
        jid = str(justice.get("justice_id", ""))
        if not jid:
            return None
        gen_id = f"GEN-JUR-{jid}"
        if gen_id in self.geniuses:
            return None
        vec_raw = justice.get("vec")
        if vec_raw is not None and len(vec_raw) == self.prior.dimensions:
            vec = normalize_vec(np.array(vec_raw, dtype=np.float32))
        else:
            vec = self.prior.get_tradition_centroid("constitutional_law")
        phil = str(justice.get("philosophy_label", "Structuralist"))
        name = f"Justice {justice.get('name', 'Magistrate')}"
        treatise = f"{phil} Doctrine — Landmark Synthesis ({state_obj.name}, Yr {int(year)})"
        agent = GeniusAgent(
            agent_id=gen_id,
            name=name,
            state_id=int(state_obj.id),
            body_id="homeworld",
            domain="constitutional_jurist",
            treatise_title=treatise,
            vec=vec,
            axis_shifts={"institutional_order_vs_critical_rupture": -0.25, "orthodoxy_vs_syncretism": +0.20},
            breakthrough_power=round(min(1.0, 0.55 + 0.12 * int(justice.get("landmarks_authored", 1))), 3),
            corpus_inspiration={"source_file": corpus_source or "judicial_doctrine", "excerpt": ruling_excerpt[:240]},
            age=float(justice.get("age", 58.0)),
            active=True,
            breakthrough_triggered=True,
            breakthrough_year=round(float(year), 1),
            work_content={
                "thesis": ruling_excerpt[:260] or f"Synthesizes {phil} constitutional methodology into binding precedent.",
                "corpus_source": corpus_source or "judicial_doctrine",
                "axis_shifts": {"institutional_order_vs_critical_rupture": -0.25, "orthodoxy_vs_syncretism": +0.20},
                "mechanism": "landmark_precedent_synthesis",
                "world_effect": f"Strengthens judicial doctrine ({phil}) & shifts order/syncretism axes",
            },
        )
        self.geniuses[gen_id] = agent
        return {
            "type": "genius_breakthrough",
            "severity": "major",
            "state_id": int(state_obj.id),
            "state_name": state_obj.name,
            "causes": ["landmark_supersession", "kuhnian_paradigm_shift"],
            "msg": f"PARADIGM JURIST: {name} ({phil}, {justice.get('lineage_name', '')}) inducted into Geniuses after landmark rulings in {state_obj.name}.",
        }

    def _seed_initial_organizations(self, states: list[Any]) -> None:
        archetype_keys = list(ORG_ARCHETYPES.keys())
        for idx, arch_key in enumerate(archetype_keys):
            hq_state = states[idx % len(states)]
            self._create_organization(
                archetype=arch_key,
                hq_state=hq_state,
                scale="sub_planetary",
            )

    def _create_organization(
        self,
        archetype: str,
        hq_state: Any,
        scale: str = "sub_planetary",
        custom_name: str | None = None,
        custom_vec: np.ndarray | None = None,
        custom_axes: dict[str, float] | None = None,
        parent_org_id: str | None = None,
        hq_body_id: str = "homeworld",
    ) -> Organization:
        spec = ORG_ARCHETYPES[archetype]
        oid = f"org_{self._next_org_num}"
        self._next_org_num += 1

        if custom_vec is not None and custom_axes is not None:
            vec = normalize_vec(custom_vec)
            axes = dict(custom_axes)
        else:
            c_vec, axes = self.prior.blend_traditions(
                spec["tradition_weights"],
                axis_offsets=spec["axis_profile"],
            )
            _, sample_vec, _ = self.prior.sample_concept_near_tradition(self.rng)
            vec = interpolate_vectors(c_vec, sample_vec, alpha=0.22)

        templates = spec["name_templates"]
        base_name = custom_name or templates[(self._next_org_num - 2) % len(templates)]
        if not custom_name and any(o.name == base_name for o in self.organizations.values()):
            base_name = f"{base_name} ({hq_state.name.split()[0]})"

        org = Organization(
            org_id=oid,
            name=base_name,
            archetype=archetype,
            scale=scale,
            hq_state_id=hq_state.id,
            hq_body_id=hq_body_id,
            presence_states={hq_state.id},
            presence_bodies={hq_body_id},
            vec=vec.copy(),
            founder_vec=vec.copy(),
            axes=axes,
            branch_vectors={f"state:{hq_state.id}": vec.copy()},
            branch_light_lag_min={f"state:{hq_state.id}": 0.0},
            capital=float(self.rng.uniform(1.8, 3.6)),
            legitimacy=float(self.rng.uniform(0.55, 0.75)),
            cohesion=float(self.rng.uniform(0.75, 0.92)),
            parent_org_id=parent_org_id,
        )
        self.organizations[oid] = org
        self.org_graph.add_node(oid, name=org.name, archetype=archetype, scale=scale)
        if parent_org_id and self.org_graph.has_node(parent_org_id):
            self.org_graph.add_edge(parent_org_id, oid, relation="schismFrom")
        return org

    def _compose_treatise_title(self, domain: str, d_spec: dict[str, Any], inspiration: dict[str, Any], state_obj: Any, year: float) -> str:
        """Generates varied, grounded treatise titles from the genius's corpus inspiration rather than 1 stock string."""
        raw_src = str(inspiration.get("source_file", "") or "")
        # Strip leading theme tag (1_-6_), author bracket tags, Dewey/call numbers, parenthetical metadata, and extension
        clean_src = re.sub(r"^[1-6]_", "", raw_src)
        clean_src = re.sub(r"\.txt$", "", clean_src, flags=re.IGNORECASE)
        clean_src = re.sub(r"\[[^\]]*\]", "", clean_src)
        clean_src = re.sub(r"\([^)]*\)", "", clean_src)
        clean_src = re.sub(r"^\s*\d+(?:\.\d+)?\.?\s*", "", clean_src)
        clean_src = re.sub(r"[_]+", " ", clean_src)
        # Keep main title before subtitle colon if clean, and normalize spacing
        clean_src = re.sub(r"\s+", " ", clean_src).strip(" -_:,.")
        # Keep concise thematic cue (up to 6 words) without trailing stopwords or unclosed parens
        stopwords = {"of", "in", "on", "at", "to", "for", "by", "from", "with", "and", "or", "the", "a", "an", "as", "vs"}
        words = [w.strip("()[]") for w in clean_src.split() if len(w.strip("()[]")) > 1][:6]
        while words and (words[-1].lower().strip(",.;:") in stopwords or words[-1].isdigit()):
            words.pop()
        if words:
            words[-1] = words[-1].rstrip(",.;:")
        cue = " ".join(words) if words else d_spec.get("treatise_prefix", domain)
        frames = (
            "On {cue}",
            "Treatise on {cue}",
            "Critique of {cue}",
            "Toward a Synthesis of {cue}",
            "Foundations of {cue}",
            "An Inquiry into {cue}",
            "Principles of {cue}",
            "Dialectics of {cue}",
        )
        frame = str(self.rng.choice(frames))
        short_state = state_obj.name.split()[0] if state_obj and state_obj.name else "Qamar"
        return f"{frame.format(cue=cue)} ({short_state}, Y{int(year)})"

    def _spawn_genius(self, state_obj: Any, year: float) -> GeniusAgent:
        gid = f"gen_{self._next_genius_num}"
        self._next_genius_num += 1

        domain = str(self.rng.choice(list(GENIUS_DOMAINS.keys())))
        d_spec = GENIUS_DOMAINS[domain]
        t_a, t_b = d_spec["bridge_pair"]
        vec, inspiration = synthesize_genius_vector(self.rng, self.prior, t_a, t_b)

        first = str(self.rng.choice(GENIUS_FIRST_NAMES))
        last = str(self.rng.choice(GENIUS_SURNAMES))
        full_name = f"{first} {last}"
        treatise = self._compose_treatise_title(domain, d_spec, inspiration, state_obj, year)

        statute_desc = str((d_spec.get("mechanism_statute") or {}).get("formula_desc", "") or "epistemic synthesis")
        axis_desc = ", ".join(f"{k.split('_')[0]} {v:+.2f}" for k, v in (d_spec.get("axis_shifts") or {}).items())
        work_content = {
            "thesis": str(inspiration.get("excerpt", ""))[:280],
            "corpus_source": str(inspiration.get("source_file", "")),
            "axis_shifts": dict(d_spec["axis_shifts"]),
            "mechanism": str(d_spec.get("mechanism_id", "")),
            "world_effect": f"Statute: {statute_desc} | Axes: {axis_desc}",
        }

        genius = GeniusAgent(
            agent_id=gid,
            name=full_name,
            state_id=state_obj.id,
            body_id="homeworld",
            domain=domain,
            treatise_title=treatise,
            vec=vec,
            axis_shifts=dict(d_spec["axis_shifts"]),
            breakthrough_power=float(self.rng.uniform(0.65, 1.0)),
            corpus_inspiration=inspiration,
            age=float(self.rng.uniform(24.0, 36.0)),
            lifespan=float(self.rng.uniform(72.0, 92.0)),
            work_content=work_content,
        )
        self.geniuses[gid] = genius
        self.intellectual_graph.add_node(gid, name=full_name, kind="genius", domain=domain)
        return genius

    def step(
        self,
        dt: float,
        year: float,
        states: list[Any],
        tech_engine: Any,
        geopolitics: Any,
        ideology_engine: Any | None = None,
        institutions_mgr: Any | None = None,
        kg: Any | None = None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        states_by_id = {s.id: s for s in states}

        orbital_unlocked = (
            "rocketry" in tech_engine.unlocked
            or "satellites" in geopolitics.unlocked_milestones
            or tech_engine.total_tech_level >= 0.90
        )
        interplanetary_unlocked = (
            "space_elev" in tech_engine.unlocked
            or "fusion" in tech_engine.unlocked
            or "space_elevator" in geopolitics.unlocked_milestones
            or tech_engine.total_tech_level >= 1.65
        )

        # ------------------------------------------------------------------
        # 1. Step Organizations: Capital, Expansion, Light-Lag Drift & Schisms
        # ------------------------------------------------------------------
        new_schism_orgs: list[tuple[Organization, Any, str, np.ndarray]] = []

        for org in list(self.organizations.values()):
            hq_state = states_by_id.get(org.hq_state_id, states[0])
            scale_idx = SCALES.index(org.scale)

            # Superlinear administrative & light-lag governance overhead
            n_branches = max(1, len(org.presence_states) + len(org.presence_bodies) - 1)
            coord_friction = 0.04 * (n_branches ** 1.15 - 1.0)
            lag_penalty = 0.03 * np.log1p(org.max_light_lag_min)

            # Archetype-specific accumulation dynamics
            if org.archetype == "capitalist_syndicate":
                growth = (0.35 + 0.55 * float(hq_state.development)) * (1.0 + 0.25 * scale_idx)
            elif org.archetype == "commons_league":
                growth = (0.28 + 0.45 * float(hq_state.instability)) * (1.0 + 0.15 * scale_idx)
            elif org.archetype == "religious_order":
                growth = (0.30 + 0.30 * float(hq_state.environmental_awareness)) * (1.0 + 0.20 * scale_idx)
            elif org.archetype == "epistemic_academy":
                growth = (0.25 + 0.60 * tech_engine.progress_fraction()) * (1.0 + 0.25 * scale_idx)
            else:  # imperial_hegemon
                growth = (0.32 + 0.45 * float(hq_state.development)) * (1.0 + 0.22 * scale_idx)

            org.capital = float(max(0.5, org.capital + (growth - coord_friction) * dt))
            org.cohesion = float(np.clip(org.cohesion + (0.015 - 0.02 * lag_penalty - 0.01 * coord_friction) * dt, 0.10, 1.0))

            # Cross-border chapter expansion
            if len(org.presence_states) < len(states) and org.capital > 3.2 and self.rng.random() < 0.08 * dt:
                cand_states = [s for s in states if s.id not in org.presence_states]
                if cand_states:
                    target_s = cand_states[int(self.rng.integers(0, len(cand_states)))]
                    org.presence_states.add(target_s.id)
                    b_key = f"state:{target_s.id}"
                    org.branch_vectors[b_key] = org.vec.copy()
                    org.branch_light_lag_min[b_key] = 0.02 * abs(target_s.id - org.hq_state_id)

            # Scale Promotion check
            promoted_to = org.promote_scale_if_eligible(orbital_unlocked, interplanetary_unlocked)
            if promoted_to:
                self.org_graph.nodes[org.org_id]["scale"] = promoted_to
                events.append({
                    "type": "org_scale",
                    "severity": "major" if promoted_to in ("orbital", "interplanetary") else "minor",
                    "state_id": hq_state.id,
                    "state_name": hq_state.name,
                    "causes": ["technological_research", "diplomatic_alignment"],
                    "msg": f"Organizational Scale-Up: {org.name} ({ORG_ARCHETYPES[org.archetype]['label']}) expanded to {promoted_to.replace('_', ' ').upper()} scope!",
                })

            # Branch-to-HQ Drift under local ideology & light-lag isolation
            for b_key, b_vec in list(org.branch_vectors.items()):
                tau = org.branch_light_lag_min.get(b_key, 0.0)
                if b_key.startswith("state:"):
                    sid = int(b_key.split(":")[1])
                    if ideology_engine and sid in ideology_engine.polity_factions and ideology_engine.polity_factions[sid]:
                        local_pull = ideology_engine.polity_factions[sid][0].vec
                    else:
                        local_pull = org.vec
                else:
                    # Off-world / orbital branch pulls toward cosmic/autonomy paradigms
                    local_pull = self.prior.get_tradition_centroid("postcolonial_decolonial")

                drift_rate = float(np.clip((0.012 + 0.008 * np.log1p(tau)) * dt, 0.0, 0.15))
                new_b_vec = drift_vector(b_vec, local_pull, step_rate=drift_rate)
                # HQ enforcement pulls branch back inversely to light-lag tau
                hq_enforcement = float(np.clip(0.008 / (1.0 + 0.35 * tau) * dt, 0.0, 0.08))
                new_b_vec = drift_vector(new_b_vec, org.vec, step_rate=hq_enforcement)
                org.branch_vectors[b_key] = new_b_vec

                # Branch Secession / Schism if peripheral branch drifts too far from HQ
                if (
                    len(self.organizations) + len(new_schism_orgs) < self.MAX_ORGS
                    and b_key != f"state:{org.hq_state_id}"
                    and cosine_similarity(new_b_vec, org.vec) < 0.87
                ):
                    sec_state = states_by_id.get(int(b_key.split(":")[1]), hq_state) if b_key.startswith("state:") else hq_state
                    new_schism_orgs.append((org, sec_state, b_key, new_b_vec.copy()))
                    del org.branch_vectors[b_key]
                    break

        for parent_org, sec_state, b_key, b_vec in new_schism_orgs:
            loc_tag = b_key.split(":")[1].replace("_", " ").title() if ":" in b_key else sec_state.name.split()[0]
            child_axes = dict(parent_org.axes)
            child_axes["autonomy_vs_centralism"] = float(np.clip(child_axes["autonomy_vs_centralism"] - 0.35, -1.0, 1.0))
            child_org = self._create_organization(
                archetype=parent_org.archetype,
                hq_state=sec_state,
                scale="sub_planetary" if b_key.startswith("state:") else "orbital",
                custom_name=f"Autonomous {parent_org.name.split()[0]} Chapter ({loc_tag})",
                custom_vec=b_vec,
                custom_axes=child_axes,
                parent_org_id=parent_org.org_id,
                hq_body_id="homeworld" if b_key.startswith("state:") else b_key.split(":")[1],
            )
            parent_org.capital *= 0.75
            if kg is not None:
                from engine.knowledge_graph import SIM
                kg.graph.add((SIM[child_org.org_id], RDF.type, SIM.MultiScaleOrganization))
                kg.graph.add((SIM[child_org.org_id], RDFS.label, Literal(child_org.name)))
                kg.graph.add((SIM[child_org.org_id], SIM.schismFrom, SIM[parent_org.org_id]))

            events.append({
                "type": "org_schism",
                "severity": "major",
                "state_id": sec_state.id,
                "state_name": sec_state.name,
                "causes": ["border_contagion", "meme_pressure"],
                "msg": f"Organizational Secession: {child_org.name} broke away from {parent_org.name} due to doctrinal & light-lag drift!",
            })

        # Grassroots Sub-Planetary Formation when local stress or vacuum rises
        if len(self.organizations) < self.MAX_ORGS and self.rng.random() < 0.04 * dt:
            stressed = [s for s in states if float(s.instability) > 0.42]
            if stressed:
                sp_state = stressed[int(self.rng.integers(0, len(stressed)))]
                arch_pick = "commons_league" if sp_state.environmental_stance >= 0 else str(self.rng.choice(list(ORG_ARCHETYPES.keys())))
                grass_org = self._create_organization(archetype=arch_pick, hq_state=sp_state, scale="sub_planetary")
                events.append({
                    "type": "org_founded",
                    "severity": "minor",
                    "state_id": sp_state.id,
                    "state_name": sp_state.name,
                    "causes": ["meme_pressure", "high_psi_crisis"],
                    "msg": f"New Sub-Planetary Movement in {sp_state.name}: {grass_org.name} ({ORG_ARCHETYPES[arch_pick]['label']}) formed.",
                })

        # ------------------------------------------------------------------
        # 2. Spawn & Step Paradigm-Shifting Geniuses (Kuhnian Symmetry Breakers)
        # ------------------------------------------------------------------
        active_geniuses = [g for g in self.geniuses.values() if g.active]
        if (year - self._last_spawn_check_year) >= 6.0 and len(active_geniuses) < self.MAX_ACTIVE_GENIUSES:
            self._last_spawn_check_year = year
            # Superlinear hub weighting (pop^1.15) + anomaly crisis bonus
            weights = np.array([
                ((max(1e5, float(s.population)) / 1e6) ** 1.15) * (1.0 + 1.4 * float(s.instability))
                for s in states
            ], dtype=float)
            probs = weights / max(1e-9, weights.sum())
            spawn_prob = min(0.55, 0.14 + 0.12 * tech_engine.progress_fraction())
            if self.rng.random() < spawn_prob:
                chosen_s = states[int(self.rng.choice(len(states), p=probs))]
                g = self._spawn_genius(chosen_s, year)
                events.append({
                    "type": "genius_emergence",
                    "severity": "minor",
                    "state_id": chosen_s.id,
                    "state_name": chosen_s.name,
                    "causes": ["technological_research", "meme_pressure"],
                    "msg": f"Rising Thinker in {chosen_s.name}: {g.name} ({GENIUS_DOMAINS[g.domain]['title']}) began formulating '{g.treatise_title}'.",
                })

        for g in list(self.geniuses.values()):
            if not g.active:
                continue
            g.age += dt
            s_obj = states_by_id.get(g.state_id, states[0])

            if g.age > g.lifespan:
                g.active = False
                continue

            if not g.breakthrough_triggered:
                local_psi = float(s_obj.instability)
                trigger_p = (0.035 + 0.14 * local_psi * g.breakthrough_power) * min(2.0, dt)
                if self.rng.random() < trigger_p:
                    ev = self._execute_paradigm_shift(
                        g, s_obj, year, ideology_engine, institutions_mgr, kg
                    )
                    events.append(ev)

        # ------------------------------------------------------------------
        # 3. Evolve Enduring Schools of Thought & Prune Ancient Inactive History
        # ------------------------------------------------------------------
        for school in self.schools.values():
            _, rand_vec, _ = self.prior.sample_concept_near_tradition(self.rng)
            school.revisionist_vec = drift_vector(school.revisionist_vec, rand_vec, step_rate=0.004 * dt)

        inactive_gids = [gid for gid, g in self.geniuses.items() if not g.active]
        if len(inactive_gids) > 24:
            for gid in inactive_gids[:-24]:
                self.geniuses.pop(gid, None)
                if self.intellectual_graph.has_node(gid):
                    self.intellectual_graph.remove_node(gid)

        if len(self.schools) > 24:
            old_sids = list(self.schools.keys())[:-24]
            for sid in old_sids:
                self.schools.pop(sid, None)
                if self.intellectual_graph.has_node(sid):
                    self.intellectual_graph.remove_node(sid)

        return events

    def _execute_paradigm_shift(
        self,
        genius: GeniusAgent,
        state_obj: Any,
        year: float,
        ideology_engine: Any | None,
        institutions_mgr: Any | None,
        kg: Any | None,
    ) -> dict[str, Any]:
        genius.breakthrough_triggered = True
        genius.breakthrough_year = round(float(year), 1)
        d_spec = GENIUS_DOMAINS[genius.domain]
        mech_id = d_spec["mechanism_id"]
        genius.unlocked_mechanism = mech_id
        self.unlocked_mechanisms.add(mech_id)

        adopted_names: list[str] = []
        resisted_names: list[str] = []

        # 1. Impact Multi-Scale Organizations (Adoption vs. Orthodoxy Backlash)
        for org in self.organizations.values():
            if state_obj.id not in org.presence_states and org.scale == "sub_planetary":
                continue
            affinity = cosine_similarity(org.vec, genius.vec)
            syncretism = float(org.axes.get("orthodoxy_vs_syncretism", 0.0))
            adoption_score = affinity + 0.30 * syncretism + 0.12 * float(state_obj.instability)

            if adoption_score >= 0.78:
                pull = min(0.32, 0.16 * genius.breakthrough_power)
                org.vec = drift_vector(org.vec, genius.vec, step_rate=pull)
                for ax, delta in genius.axis_shifts.items():
                    if ax in org.axes:
                        org.axes[ax] = float(np.clip(org.axes[ax] + pull * delta, -1.0, 1.0))
                org.adopted_paradigms.append(genius.agent_id)
                genius.disciples_orgs.append(org.org_id)
                adopted_names.append(org.name)
            else:
                # Orthodoxy Backlash: cohesion shock
                org.cohesion = float(max(0.10, org.cohesion - 0.14 * genius.breakthrough_power))
                genius.resisted_orgs.append(org.org_id)
                resisted_names.append(org.name)

        # 2. Warp Ideological Factions in Polity
        if ideology_engine is not None:
            ideology_engine.inject_paradigm_attractor(
                polity_id=state_obj.id,
                attractor_vec=genius.vec,
                axis_shifts=genius.axis_shifts,
                pull_strength=0.18 * genius.breakthrough_power,
            )

        # 3. Unlock New Institutional Statutory Mechanism in Polity Legislature
        if institutions_mgr is not None and state_obj.id in institutions_mgr.systems:
            from engine.institutions import StatutoryRule
            inst_sys = institutions_mgr.systems[state_obj.id]
            m_stat = d_spec["mechanism_statute"]
            if not any(r.statute_code == m_stat["statute_code"] for r in inst_sys.active_rules()):
                new_rule = StatutoryRule(
                    kind=m_stat["kind"],
                    subject=m_stat["subject"],
                    action_tags=m_stat["action_tags"],
                    effect=m_stat["effect"],
                    source_text=f"[{genius.name} Paradigm] {m_stat['source_text']}",
                    statute_code=m_stat["statute_code"],
                    proposer_meme=f"School of {genius.name}",
                    constitutional=False,
                    enacted_year=year,
                    formula_desc=m_stat["formula_desc"],
                )
                sat, _, _ = inst_sys.verifier.verify_bill(inst_sys.active_rules(), new_rule)
                if sat:
                    inst_sys._register_rule(new_rule)

        # 4. Found Persistent School of Thought in NetworkX & RDFLib
        school_id = f"school_{genius.agent_id}"
        school = SchoolOfThought(
            school_id=school_id,
            name=f"{genius.name.split()[-1]}ian School ({d_spec['title']})",
            founder_genius_id=genius.agent_id,
            founder_name=genius.name,
            domain=genius.domain,
            founded_year=year,
            vec=genius.vec.copy(),
            orthodox_vec=genius.vec.copy(),
            revisionist_vec=genius.vec.copy(),
            adherent_orgs=set(genius.disciples_orgs),
            unlocked_mechanism=mech_id,
        )
        self.schools[school_id] = school
        self.intellectual_graph.add_node(school_id, name=school.name, kind="school", domain=genius.domain)
        self.intellectual_graph.add_edge(genius.agent_id, school_id, relation="foundedSchool")
        for oid in genius.disciples_orgs:
            self.intellectual_graph.add_node(oid, kind="org")
            self.intellectual_graph.add_edge(school_id, oid, relation="adoptedBy")

        if kg is not None:
            from engine.knowledge_graph import SIM
            g_uri = SIM[f"Genius_{genius.agent_id}"]
            t_uri = SIM[f"Artifact_{genius.agent_id}"]
            s_uri = SIM[school_id]
            kg.graph.add((g_uri, RDF.type, SIM.ParadigmGenius))
            kg.graph.add((g_uri, RDFS.label, Literal(genius.name)))
            kg.graph.add((t_uri, RDF.type, SIM.ParadigmArtifact))
            kg.graph.add((t_uri, RDFS.label, Literal(genius.treatise_title)))
            kg.graph.add((t_uri, SIM.authoredBy, g_uri))
            kg.graph.add((s_uri, RDF.type, SIM.SchoolOfThought))
            kg.graph.add((s_uri, RDFS.label, Literal(school.name)))
            kg.graph.add((g_uri, SIM.foundedSchool, s_uri))

        cite_id = genius.corpus_inspiration.get("id", "")
        cite_str = f" [Corpus Synthesis: {cite_id}]" if cite_id else ""
        return {
            "type": "paradigm_shift",
            "severity": "critical",
            "state_id": state_obj.id,
            "state_name": state_obj.name,
            "causes": ["technological_research", "high_psi_crisis"],
            "msg": (
                f"PARADIGM SHIFT in {state_obj.name}! {genius.name} published '{genius.treatise_title}', "
                f"unlocking [{mech_id}] (Adopted by {len(adopted_names)} orgs, resisted by {len(resisted_names)}){cite_str}."
            ),
        }

    def summary_dict(self) -> dict[str, Any]:
        scale_counts = {sc: 0 for sc in SCALES}
        for org in self.organizations.values():
            scale_counts[org.scale] = scale_counts.get(org.scale, 0) + 1

        return {
            "scale_counts": scale_counts,
            "unlocked_mechanisms": sorted(list(self.unlocked_mechanisms)),
            "organizations": [o.to_dict() for o in self.organizations.values()],
            "geniuses": [g.to_dict() for g in self.geniuses.values()],
            "schools_of_thought": [s.to_dict() for s in self.schools.values()],
            "org_graph_edges": [
                {"from": u, "to": v, "relation": d.get("relation", "linked")}
                for u, v, d in self.org_graph.edges(data=True)
            ],
            "intellectual_edges": [
                {"from": u, "to": v, "relation": d.get("relation", "influenced")}
                for u, v, d in self.intellectual_graph.edges(data=True)
            ][-30:],
        }
