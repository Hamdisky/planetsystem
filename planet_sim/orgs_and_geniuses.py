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

# Canonical Zero-Abbreviation Human-Readable Dictionaries (Single Source of Truth)
TRADITION_FULL_NAMES: dict[str, str] = {
    "constitutional_law": "Constitutional & Legal Theory",
    "political_economy_inequality": "Political Economy & Inequality",
    "critical_surveillance_tech": "Critical Technology & Surveillance Studies",
    "general_intellectual": "General Philosophy & Intellectual History",
    "islamic_thought": "Islamic Political & Legal Thought",
    "liberal_republican_statecraft": "Liberal & Republican Statecraft",
    "postcolonial_decolonial": "Postcolonial & Decolonial Theory",
    "science_cosmos_paradigms": "Natural Science & Cosmological Paradigms",
}

AXIS_FULL_LABELS: dict[str, tuple[str, str]] = {
    "commons_vs_enclosure": ("Shared Commons & Public Ownership", "Private Enclosure & Market Control"),
    "autonomy_vs_centralism": ("Local Autonomy & Federalism", "Centralized Authority"),
    "social_solidarity_vs_individualism": ("Collective Solidarity & Mutual Aid", "Individualism & Personal Competition"),
    "orthodoxy_vs_syncretism": ("Doctrinal Orthodoxy & Purity", "Cultural Synthesis & Pluralism"),
    "precaution_vs_acceleration": ("Ecological Precaution & Restraint", "Technological Acceleration"),
    "institutional_order_vs_critical_rupture": ("Preserving Existing Institutions", "Structural Reform & Critical Rupture"),
}


def clean_book_title(raw_filename: str, max_words: int = 8) -> str:
    """Turns a corpus filename into a clean, readable book title without call numbers or tags."""
    s = re.sub(r"^[1-6]_", "", str(raw_filename or ""))
    s = re.sub(r"\.txt$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\[[^\]]*\]", "", s)
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"^\s*\d+(?:\.\d+)?\.?\s*", "", s)
    s = re.sub(r"[_]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip(" -_:,.")
    stopwords = {"of", "in", "on", "at", "to", "for", "by", "from", "with", "and", "or", "the", "a", "an", "as"}
    words = [w.strip("()[]") for w in s.split() if len(w.strip("()[]")) > 0][:max_words]
    while words and (words[-1].lower().strip(",.;:") in stopwords or words[-1].isdigit()):
        words.pop()
    if words:
        words[-1] = words[-1].rstrip(",.;:")
    return " ".join(words) if words else "Archival Treatise"


def build_plain_effects(effect_dict: dict[str, float] | None, axis_shifts: dict[str, float] | None) -> dict[str, Any]:
    """
    Translates internal statutory multipliers and 6-axis vector shifts into
    zero-abbreviation plain-English sentences with exact numeric percentages.
    """
    eff = effect_dict or {}
    axes = axis_shifts or {}
    statute_sentences: list[str] = []
    for key, val in eff.items():
        v = float(val)
        pct = round(abs(v) * 100)
        up = v >= 0
        if key == "welfare_min":
            statute_sentences.append(
                f"{'Raises' if up else 'Lowers'} the minimum public welfare spending floor by {pct} percentage points."
            )
        elif key == "tax_max":
            statute_sentences.append(
                f"{'Expands' if up else 'Restricts'} the constitutional maximum tax rate ceiling by {pct} percentage points."
            )
        elif key == "elite_accum_mult":
            statute_sentences.append(
                f"{'Accelerates' if up else 'Slows'} elite wealth accumulation by {pct}% per cycle."
            )
        elif key == "research_mult":
            statute_sentences.append(
                f"{'Accelerates' if up else 'Slows'} scientific and technological research output by {pct}%."
            )
        elif key == "development_mult":
            statute_sentences.append(
                f"{'Increases' if up else 'Reduces'} settlement economic development speed by {pct}%."
            )
        elif key == "pop_growth_mult":
            statute_sentences.append(
                f"{'Supports' if up else 'Moderates'} sustainable population growth by {pct}%."
            )
        elif key == "env_cap_gh":
            statute_sentences.append(
                f"{'Relaxes' if up else 'Tightens'} the maximum permitted greenhouse gas emissions ceiling by {pct}%."
            )
        elif key == "env_cap_ox":
            statute_sentences.append(
                f"{'Expands' if up else 'Reduces'} the maximum permitted atmospheric oxygen production target by {pct}%."
            )
        else:
            human_k = key.replace("_", " ")
            statute_sentences.append(
                f"{'Increases' if up else 'Decreases'} {human_k} by {pct}%."
            )

    axis_details: list[dict[str, Any]] = []
    axis_sentences: list[str] = []
    for ax_key, val in axes.items():
        v = float(np.clip(val, -1.0, 1.0))
        neg_lbl, pos_lbl = AXIS_FULL_LABELS.get(ax_key, (ax_key.replace("_", " "), ax_key.replace("_", " ")))
        target = pos_lbl if v >= 0 else neg_lbl
        opposite = neg_lbl if v >= 0 else pos_lbl
        pct = round(abs(v) * 100)
        strength = "strongly" if abs(v) >= 0.45 else ("moderately" if abs(v) >= 0.25 else "gently")
        sentence = f"Shifts public values {strength} ({pct}%) toward {target} rather than {opposite}."
        axis_sentences.append(sentence)
        axis_details.append({
            "axis": ax_key,
            "neg_label": neg_lbl,
            "pos_label": pos_lbl,
            "value": round(v, 3),
            "pct": pct,
            "sentence": sentence,
        })

    return {
        "statute_sentences": statute_sentences,
        "axis_sentences": axis_sentences,
        "axis_details": axis_details,
    }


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
    parent_links: list[dict[str, Any]] = field(default_factory=list)
    synthesis_triad: dict[str, Any] = field(default_factory=dict)
    plain_effects: dict[str, Any] = field(default_factory=dict)
    disciples_org_names: list[str] = field(default_factory=list)
    resisted_org_names: list[str] = field(default_factory=list)
    total_orgs_considered: int = 0
    breakthrough_readiness: dict[str, Any] = field(default_factory=dict)
    is_judicial_thinker: bool = False
    state_name: str = ""
    founded_year: float | None = None
    sub_school: str = ""
    tradition_pair: tuple[str, str] = ("", "")

    def to_dict(self) -> dict[str, Any]:
        d_spec = GENIUS_DOMAINS.get(self.domain, {})
        wc = dict(self.work_content) if self.work_content else {}
        if not wc:
            insp = self.corpus_inspiration or {}
            wc = {
                "thesis": str(insp.get("excerpt", ""))[:260],
                "corpus_source": str(insp.get("source_file", "")),
                "axis_shifts": {k: round(float(v), 2) for k, v in (self.axis_shifts or {}).items()},
                "mechanism": self.unlocked_mechanism or "",
                "world_effect": "Epistemic synthesis across intellectual traditions.",
            }
        pe = dict(getattr(self, "plain_effects", None) or {})
        if not pe:
            eff_dict = (d_spec.get("mechanism_statute") or {}).get("effect", {})
            pe = build_plain_effects(eff_dict, self.axis_shifts)
        mech_label = (self.unlocked_mechanism or d_spec.get("mechanism_id") or "").replace("_", " ").title()
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "state_id": self.state_id,
            "state_name": getattr(self, "state_name", "") or f"Polity {self.state_id}",
            "body_id": self.body_id,
            "domain": self.domain,
            "domain_title": d_spec.get("title", self.domain),
            "sub_school": getattr(self, "sub_school", "") or d_spec.get("title", self.domain),
            "tradition_pair": list(getattr(self, "tradition_pair", ("", "")) or ("", "")),
            "treatise_title": self.treatise_title,
            "age": round(self.age, 1),
            "founded_year": getattr(self, "founded_year", None),
            "active": self.active,
            "is_judicial_thinker": bool(getattr(self, "is_judicial_thinker", False) or self.domain == "constitutional_jurist" and self.agent_id.startswith("GEN-JUR-")),
            "breakthrough_power": round(self.breakthrough_power, 3),
            "breakthrough_triggered": self.breakthrough_triggered,
            "breakthrough_year": self.breakthrough_year,
            "breakthrough_readiness": dict(getattr(self, "breakthrough_readiness", None) or {}),
            "unlocked_mechanism": self.unlocked_mechanism,
            "mechanism_label": mech_label,
            "disciples_orgs": list(self.disciples_orgs),
            "resisted_orgs": list(self.resisted_orgs),
            "disciples_org_names": list(getattr(self, "disciples_org_names", None) or []),
            "resisted_org_names": list(getattr(self, "resisted_org_names", None) or []),
            "total_orgs_considered": int(getattr(self, "total_orgs_considered", 0) or (len(self.disciples_orgs) + len(self.resisted_orgs))),
            "corpus_inspiration": self.corpus_inspiration,
            "work_content": wc,
            "synthesis_triad": dict(getattr(self, "synthesis_triad", None) or {}),
            "plain_effects": pe,
            "parent_links": list(getattr(self, "parent_links", []) or []),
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
    True 3-point deterministic semantic synthesis (100% torch-free, zero-LLM):
      1. Clean complete sentence from Tradition A (Thesis)
      2. Clean complete sentence from a distinct book in Tradition B (Counterpart)
      3. Nearest complementary Bridge Book C retrieved near the blended vector
         (excluding both parent books so genuine cross-tradition discovery emerges).
    """
    c_a = prior_space.get_tradition_centroid(tradition_a)
    c_b = prior_space.get_tradition_centroid(tradition_b)
    _, vec_a, meta_a = prior_space.sample_concept_near_tradition(rng, tradition_a)

    # Pick a distinct book from Tradition B (up to 6 tries)
    vec_b = None
    meta_b: dict[str, Any] = {}
    src_a = str(meta_a.get("source_file", ""))
    for _ in range(6):
        _, vb, mb = prior_space.sample_concept_near_tradition(rng, tradition_b)
        vec_b, meta_b = vb, mb
        if str(mb.get("source_file", "")) != src_a:
            break
    src_b = str(meta_b.get("source_file", ""))

    alpha = float(rng.uniform(0.32, 0.46))
    beta = float(rng.uniform(0.30, 0.44))
    gamma = max(0.14, 1.0 - alpha - beta)
    blended = normalize_vec(alpha * c_a + beta * c_b + gamma * (0.5 * vec_a + 0.5 * vec_b))

    # Retrieve closest complementary third book excluding both parent books
    bridge_meta: dict[str, Any] = {}
    bridge_vec = blended
    if hasattr(prior_space, "query_nearest_excluding"):
        hits = prior_space.query_nearest_excluding(blended, exclude_sources={src_a, src_b}, top_k=1, max_excerpt_chars=240)
        if hits:
            bridge_meta = hits[0]
            bridge_vec = hits[0].get("vec", blended)

    clean_fn = getattr(prior_space, "extract_clean_sentence", lambda t, max_chars=240: str(t)[:max_chars])
    exc_a = clean_fn(str(meta_a.get("excerpt", "")), max_chars=230)
    exc_b = clean_fn(str(meta_b.get("excerpt", "")), max_chars=230)
    exc_c = str(bridge_meta.get("excerpt", "") or "") or exc_b
    src_c = str(bridge_meta.get("source_file", "") or src_b)

    cos_ab = round(float(cosine_similarity(vec_a, vec_b)), 3)
    cos_ac = round(float(cosine_similarity(vec_a, bridge_vec)), 3)
    cos_bc = round(float(cosine_similarity(vec_b, bridge_vec)), 3)

    triad = {
        "tradition_a": tradition_a,
        "tradition_a_label": TRADITION_FULL_NAMES.get(tradition_a, tradition_a.replace("_", " ").title()),
        "source_a_title": clean_book_title(src_a),
        "source_a_file": src_a,
        "excerpt_a": exc_a,
        "tradition_b": tradition_b,
        "tradition_b_label": TRADITION_FULL_NAMES.get(tradition_b, tradition_b.replace("_", " ").title()),
        "source_b_title": clean_book_title(src_b),
        "source_b_file": src_b,
        "excerpt_b": exc_b,
        "bridge_title": clean_book_title(src_c),
        "bridge_file": src_c,
        "excerpt_c": exc_c,
        "blend_weights": {
            "tradition_a_pct": round(alpha * 100),
            "tradition_b_pct": round(beta * 100),
            "novel_synthesis_pct": round(gamma * 100),
        },
        "affinities": {
            "tradition_a_to_b": cos_ab,
            "tradition_a_to_bridge": cos_ac,
            "tradition_b_to_bridge": cos_bc,
        },
    }

    inspiration = {
        "id": bridge_meta.get("id", meta_b.get("id", "")),
        "source_file": src_c,
        "excerpt": exc_c,
        "triad": triad,
    }
    return blended, inspiration


# Batch 18B: Deterministic Sub-School Classification (Fixes Marxist/critical political economy pooling)
_MARXIST_KEYWORDS: tuple[str, ...] = (
    "marx", "engels", "gramsci", "luxemburg", "shaikh", "amin", "poulantzas",
    "miliband", "varoufakis", "gindin", "panitch", "du bois", "cabral",
    "harvey", "wallerstein", "al-husri", "anti-duhring", "das kapital", "capital",
    "historical materialism", "dialectics", "class", "surplus value", "hegemony",
)
_INEQUALITY_KEYWORDS: tuple[str, ...] = ("piketty", "atkinson", "saez", "stiglitz", "bourdieu", "sen", "inequality")
_ECOLOGICAL_KEYWORDS: tuple[str, ...] = ("hornborg", "ostrom", "bookchin", "meadows", "georgescu", "ecology", "exergy", "vernadsky")
_MONETARY_KEYWORDS: tuple[str, ...] = ("keynes", "krugman", "hayek", "mankiw", "dalio", "varian", "smith", "central bank", "monetary")
_ISLAMIC_KEYWORDS: tuple[str, ...] = ("shatibi", "khaldun", "ghazali", "abu zayd", "bennabi", "jabri", "sharia", "fiqh", "islam", "waqf", "maqasid")
_DECOLONIAL_KEYWORDS: tuple[str, ...] = ("alatas", "santos", "quijano", "fanon", "chakrabarty", "decolon", "postcolon", "mignolo", "ahmad")
_CONST_KEYWORDS: tuple[str, ...] = ("constitution", "unger", "kennedy", "acemoglu", "levitsky", "horwitz", "bobbitt", "dworkin", "court")


def classify_sub_school(trad_a: str, trad_b: str, filenames: list[str], domain: str) -> str:
    """Deterministically assigns an accurate sub-school label from retrieved corpus filenames."""
    blob = " ".join(str(x or "").lower() for x in filenames)
    if any(k in blob for k in _MARXIST_KEYWORDS):
        return "Historical Materialist / Marxist"
    if any(k in blob for k in _ECOLOGICAL_KEYWORDS):
        return "Ecological & Biophysical Economist"
    if any(k in blob for k in _ISLAMIC_KEYWORDS):
        return "Islamic Legal-Ethical Thinker"
    if any(k in blob for k in _DECOLONIAL_KEYWORDS):
        return "Postcolonial & Decolonial Theorist"
    if any(k in blob for k in _INEQUALITY_KEYWORDS):
        return "Inequality & Welfare Economist"
    if any(k in blob for k in _MONETARY_KEYWORDS):
        return "Monetary & Trade Economist"
    if any(k in blob for k in _CONST_KEYWORDS):
        return "Critical Constitutionalist"
    if "science_cosmos_paradigms" in (trad_a, trad_b):
        return "Systems & Cosmological Scientist"
    return GENIUS_DOMAINS.get(domain, {}).get("title", domain)


def _domain_for_tradition_pair(t_a: str, t_b: str) -> str:
    pair = {t_a, t_b}
    if "islamic_thought" in pair:
        return "theologian_mystic"
    if "constitutional_law" in pair:
        return "constitutional_jurist"
    if "critical_surveillance_tech" in pair:
        return "political_economist"
    if "political_economy_inequality" in pair and "liberal_republican_statecraft" in pair:
        return "macroeconomist"
    if "political_economy_inequality" in pair:
        return "political_economist"
    if "science_cosmos_paradigms" in pair and "postcolonial_decolonial" in pair:
        return "systems_scientist"
    if "science_cosmos_paradigms" in pair:
        return "natural_philosopher"
    return "cultural_aesthetic"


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
    INTELLECTUAL_RELATIONS: tuple[str, ...] = (
        "influencedBy",
        "synthesizedFrom",
        "refutedBy",
        "foundedSchool",
        "adoptedBy",
    )
    TAU_MEMORY_YEARS: float = 1800.0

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
        self.archived_treatises: list[dict[str, Any]] = []
        self.schools: dict[str, SchoolOfThought] = {}
        self.unlocked_mechanisms: set[str] = set()
        self.tradition_pair_counts: dict[str, int] = {}
        self.effective_max_geniuses: int = self.MAX_ACTIVE_GENIUSES
        self.effective_max_orgs: int = self.MAX_ORGS
        self.effective_tau_memory_years: float = self.TAU_MEMORY_YEARS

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
        if not hasattr(self, "archived_treatises") or self.archived_treatises is None:
            self.archived_treatises = []
        if not hasattr(self, "tradition_pair_counts") or self.tradition_pair_counts is None:
            self.tradition_pair_counts = {}
        for attr, default in (
            ("effective_max_geniuses", self.MAX_ACTIVE_GENIUSES),
            ("effective_max_orgs", self.MAX_ORGS),
            ("effective_tau_memory_years", self.TAU_MEMORY_YEARS),
        ):
            if not hasattr(self, attr) or getattr(self, attr) is None:
                setattr(self, attr, default)
        for g in getattr(self, "geniuses", {}).values():
            if not hasattr(g, "parent_links") or g.parent_links is None:
                g.parent_links = []
        if self.prior is None:
            try:
                self.prior = get_prior_space()
            except Exception:
                self.prior = None

    def _compute_endogenous_caps(self, states: list[Any], tech_engine: Any | None = None) -> None:
        """
        Batch 18B: Scales genius & org caps softly with log10(N_system) and stretches
        epistemic memory horizon tau_mem with archival/computing/vault technologies.
        """
        total_n = max(100.0, sum(float(getattr(s, "population", 0.0)) for s in states) if states else 100.0)
        log_n = float(np.log10(total_n))
        self.effective_max_geniuses = int(min(24, max(6, 4 + int(1.5 * log_n))))
        self.effective_max_orgs = int(min(48, max(18, 12 + int(3.0 * log_n))))
        unlocked = set(getattr(tech_engine, "unlocked", set()) or []) if tech_engine else set()
        mem_mult = (
            1.0
            + (1.2 if "archival_indexing" in unlocked else 0.0)
            + (1.5 if "computers" in unlocked else 0.0)
            + (1.8 if "dtn_routing" in unlocked else 0.0)
            + (2.5 if "cold_storage_vaults" in unlocked else 0.0)
        )
        self.effective_tau_memory_years = round(float(self.TAU_MEMORY_YEARS * mem_mult), 1)

    def sample_balanced_tradition_pair(self) -> tuple[str, str]:
        """
        Samples across ALL 28 unordered tradition pairs using inverse-count
        anti-repetition weighting P(a,b) proportional to 1 / (1 + count_ab),
        preventing thematic pooling into 7 hardcoded bridge pairs.
        """
        trads = sorted(list(getattr(self.prior, "tradition_centroids", {}).keys())) if self.prior else []
        if len(trads) < 2:
            trads = sorted(list(TRADITION_FULL_NAMES.keys()))
        pairs: list[tuple[str, str]] = []
        weights: list[float] = []
        counts = getattr(self, "tradition_pair_counts", {}) or {}
        for i in range(len(trads)):
            for j in range(i + 1, len(trads)):
                a, b = trads[i], trads[j]
                key = f"{a}|{b}"
                pairs.append((a, b))
                weights.append(1.0 / (1.0 + float(counts.get(key, 0))))
        w_arr = np.asarray(weights, dtype=np.float64)
        probs = w_arr / max(1e-12, float(w_arr.sum()))
        chosen = pairs[int(self.rng.choice(len(pairs), p=probs))]
        ckey = f"{chosen[0]}|{chosen[1]}"
        if not hasattr(self, "tradition_pair_counts") or self.tradition_pair_counts is None:
            self.tradition_pair_counts = {}
        self.tradition_pair_counts[ckey] = int(self.tradition_pair_counts.get(ckey, 0)) + 1
        return chosen

    def _link_treatise_lineage(
        self,
        genius: GeniusAgent,
        year: float,
        kg: Any | None = None,
    ) -> list[dict[str, Any]]:
        """
        Computes directed treatise-to-treatise lineage edges strictly from
        prior_embeddings cosine geometry, temporal epistemic decay, and shared
        polity/organization transmission bonuses.
        """
        if not hasattr(genius, "parent_links") or genius.parent_links is None:
            genius.parent_links = []
        t_j = float(genius.breakthrough_year if genius.breakthrough_year is not None else year)
        my_orgs = set(genius.disciples_orgs or [])
        candidates: list[tuple[float, float, float, GeniusAgent]] = []

        for other in self.geniuses.values():
            if other.agent_id == genius.agent_id:
                continue
            if not other.breakthrough_triggered:
                continue
            t_i = float(other.breakthrough_year if other.breakthrough_year is not None else 0.0)
            if t_i > t_j:
                continue
            dt_yr = max(0.0, t_j - t_i)
            sim = float(cosine_similarity(other.vec, genius.vec))
            tau_mem = max(self.TAU_MEMORY_YEARS, float(getattr(self, "effective_tau_memory_years", self.TAU_MEMORY_YEARS)))
            decay = float(np.exp(-dt_yr / tau_mem))
            same_polity = 1.0 if other.state_id == genius.state_id else 0.0
            shared_org = 1.0 if (my_orgs and (my_orgs & set(other.disciples_orgs or []))) else 0.0
            tx_bonus = 1.0 + 0.35 * same_polity + 0.25 * shared_org
            score = max(0.0, sim) * decay * tx_bonus

            # Max axis divergence for rupture/refutation detection
            max_axis_div = 0.0
            for ax in set(genius.axis_shifts or {}) | set(other.axis_shifts or {}):
                d_val = abs(float((genius.axis_shifts or {}).get(ax, 0.0)) - float((other.axis_shifts or {}).get(ax, 0.0)))
                if d_val > max_axis_div:
                    max_axis_div = d_val
            candidates.append((score, sim, max_axis_div, other))

        candidates.sort(key=lambda item: item[0], reverse=True)
        links: list[dict[str, Any]] = []

        # 1. Dialectical Synthesis (two strong parents with low mutual cosine)
        strong_pool = [c for c in candidates[:6] if c[0] >= 0.22]
        synth_pair: tuple[GeniusAgent, GeniusAgent, float, float] | None = None
        if len(strong_pool) >= 2:
            best_a, best_b = strong_pool[0], strong_pool[1]
            mutual_cos = float(cosine_similarity(best_a[3].vec, best_b[3].vec))
            if mutual_cos < 0.45:
                synth_pair = (best_a[3], best_b[3], best_a[0], best_b[0])

        if synth_pair is not None:
            pa, pb, sa, sb = synth_pair
            links.append({"from": pa.agent_id, "to": genius.agent_id, "relation": "synthesizedFrom", "weight": round(sa, 3), "year": round(t_j, 1)})
            links.append({"from": pb.agent_id, "to": genius.agent_id, "relation": "synthesizedFrom", "weight": round(sb, 3), "year": round(t_j, 1)})
        else:
            # 2. Direct Influence (top 1-2 predecessors)
            for sc, _sim, _div, parent in candidates[:2]:
                if sc >= 0.28:
                    links.append({"from": parent.agent_id, "to": genius.agent_id, "relation": "influencedBy", "weight": round(sc, 3), "year": round(t_j, 1)})

        # 3. Refutation / Rupture (negative cosine or sharp axis divergence in same domain/polity)
        already = {ln["from"] for ln in links}
        refute_cands = [
            (div, -sim, other)
            for _sc, sim, div, other in candidates
            if other.agent_id not in already and (sim <= -0.18 or (div >= 0.80 and (other.domain == genius.domain or other.state_id == genius.state_id)))
        ]
        if refute_cands:
            refute_cands.sort(key=lambda x: (x[0], x[1]), reverse=True)
            div, neg_sim, target = refute_cands[0]
            r_weight = round(min(1.0, max(0.25, 0.5 * div + 0.5 * max(0.0, neg_sim))), 3)
            links.append({"from": target.agent_id, "to": genius.agent_id, "relation": "refutedBy", "weight": r_weight, "year": round(t_j, 1)})

        genius.parent_links = list(links)
        if not self.intellectual_graph.has_node(genius.agent_id):
            self.intellectual_graph.add_node(genius.agent_id, name=genius.name, kind="genius", domain=genius.domain)
        for ln in links:
            self.intellectual_graph.add_node(ln["from"], kind="genius")
            self.intellectual_graph.add_edge(ln["from"], ln["to"], relation=ln["relation"], weight=ln["weight"], year=ln["year"])
            if kg is not None:
                from engine.knowledge_graph import SIM
                kg.graph.add((SIM[f"Artifact_{ln['to']}"], SIM[ln["relation"]], SIM[f"Artifact_{ln['from']}"]))
        return links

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
        clean_ruling = ruling_excerpt.strip() or f"Synthesizes {phil} constitutional methodology into binding precedent."
        j_axes = {"institutional_order_vs_critical_rupture": -0.25, "orthodoxy_vs_syncretism": +0.20}
        agent = GeniusAgent(
            agent_id=gen_id,
            name=name,
            state_id=int(state_obj.id),
            state_name=str(state_obj.name),
            body_id="homeworld",
            domain="constitutional_jurist",
            treatise_title=treatise,
            vec=vec,
            axis_shifts=j_axes,
            breakthrough_power=round(min(1.0, 0.55 + 0.12 * int(justice.get("landmarks_authored", 1))), 3),
            corpus_inspiration={"source_file": corpus_source or "judicial_doctrine", "excerpt": clean_ruling[:260]},
            age=float(justice.get("age", 58.0)),
            founded_year=round(float(year), 1),
            active=True,
            is_judicial_thinker=True,
            breakthrough_triggered=True,
            breakthrough_year=round(float(year), 1),
            work_content={
                "thesis": clean_ruling[:260],
                "corpus_source": clean_book_title(corpus_source) if corpus_source else "Apex Court Landmark Precedent",
                "axis_shifts": dict(j_axes),
                "mechanism": "landmark_precedent_synthesis",
                "world_effect": f"Establishes binding constitutional doctrine rooted in {phil} reasoning.",
            },
            plain_effects=build_plain_effects({}, j_axes),
        )
        self.geniuses[gen_id] = agent
        self._link_treatise_lineage(agent, year)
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

        t_a, t_b = self.sample_balanced_tradition_pair()
        domain = _domain_for_tradition_pair(t_a, t_b)
        d_spec = GENIUS_DOMAINS[domain]
        vec, inspiration = synthesize_genius_vector(self.rng, self.prior, t_a, t_b)

        first = str(self.rng.choice(GENIUS_FIRST_NAMES))
        last = str(self.rng.choice(GENIUS_SURNAMES))
        full_name = f"{first} {last}"
        treatise = self._compose_treatise_title(domain, d_spec, inspiration, state_obj, year)
        triad = inspiration.get("triad") or {}
        sub_school = classify_sub_school(
            t_a, t_b,
            [str(triad.get("source_a_file", "")), str(triad.get("source_b_file", "")), str(triad.get("bridge_file", ""))],
            domain,
        )
        eff_dict = (d_spec.get("mechanism_statute") or {}).get("effect", {})
        plain_eff = build_plain_effects(eff_dict, d_spec.get("axis_shifts"))
        work_content = {
            "thesis": str(triad.get("excerpt_c") or inspiration.get("excerpt", ""))[:260],
            "corpus_source": str(triad.get("bridge_title") or clean_book_title(str(inspiration.get("source_file", "")))),
            "axis_shifts": dict(d_spec["axis_shifts"]),
            "mechanism": str(d_spec.get("mechanism_id", "")),
            "world_effect": " ".join(plain_eff.get("statute_sentences", []) + plain_eff.get("axis_sentences", [])) or "Epistemic synthesis.",
        }

        genius = GeniusAgent(
            agent_id=gid,
            name=full_name,
            state_id=state_obj.id,
            state_name=str(state_obj.name),
            body_id="homeworld",
            domain=domain,
            treatise_title=treatise,
            vec=vec,
            axis_shifts=dict(d_spec["axis_shifts"]),
            breakthrough_power=float(self.rng.uniform(0.65, 1.0)),
            corpus_inspiration=inspiration,
            age=float(self.rng.uniform(24.0, 36.0)),
            founded_year=round(float(year), 1),
            lifespan=float(self.rng.uniform(72.0, 92.0)),
            work_content=work_content,
            synthesis_triad=triad,
            plain_effects=plain_eff,
            sub_school=sub_school,
            tradition_pair=(t_a, t_b),
            breakthrough_readiness={
                "probability_pct": round((0.035 + 0.14 * float(getattr(state_obj, "instability", 0.15)) * 0.8) * 100.0, 1),
                "stress_pct": round(float(getattr(state_obj, "instability", 0.15)) * 100.0, 1),
                "reason": "Gathering empirical evidence and building a receptive intellectual circle.",
            },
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
        self._compute_endogenous_caps(states, tech_engine)

        canon_lvl = float(getattr(tech_engine, "canonical_tech_level", tech_engine.total_tech_level))
        orbital_unlocked = (
            "rocketry" in tech_engine.unlocked
            or "satellites" in geopolitics.unlocked_milestones
            or canon_lvl >= 0.90
        )
        interplanetary_unlocked = (
            "space_elev" in tech_engine.unlocked
            or "fusion" in tech_engine.unlocked
            or "space_elevator" in geopolitics.unlocked_milestones
            or canon_lvl >= 1.65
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
                    len(self.organizations) + len(new_schism_orgs) < int(getattr(self, "effective_max_orgs", self.MAX_ORGS))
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
        if len(self.organizations) < int(getattr(self, "effective_max_orgs", self.MAX_ORGS)) and self.rng.random() < 0.04 * dt:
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
        if (year - self._last_spawn_check_year) >= 6.0 and len(active_geniuses) < int(getattr(self, "effective_max_geniuses", self.MAX_ACTIVE_GENIUSES)):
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
                annual_pct = round(min(99.0, (0.035 + 0.14 * local_psi * g.breakthrough_power) * 100.0), 1)
                if local_psi >= 0.45:
                    reason = "High local political stress is accelerating demand for a new paradigm."
                elif local_psi >= 0.22:
                    reason = "Moderate civic tension is gradually opening room for this synthesis."
                else:
                    reason = "Relative calm is slowing breakthrough pressure while ideas mature."
                g.breakthrough_readiness = {
                    "probability_pct": annual_pct,
                    "stress_pct": round(local_psi * 100.0, 1),
                    "maturity_pct": round(min(100.0, max(5.0, ((g.age - 24.0) / 36.0) * 100.0)), 1),
                    "reason": reason,
                }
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
            if not hasattr(self, "archived_treatises") or self.archived_treatises is None:
                self.archived_treatises = []
            for gid in inactive_gids[:-24]:
                old_g = self.geniuses.pop(gid, None)
                if old_g is not None and old_g.breakthrough_triggered:
                    self.archived_treatises.append(old_g.to_dict())
                    if len(self.archived_treatises) > 48:
                        self.archived_treatises = self.archived_treatises[-48:]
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
        eligible_count = 0
        for org in self.organizations.values():
            if state_obj.id not in org.presence_states and org.scale == "sub_planetary":
                continue
            eligible_count += 1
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
        genius.disciples_org_names = list(adopted_names)
        genius.resisted_org_names = list(resisted_names)
        genius.total_orgs_considered = eligible_count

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

        # Link this treatise to predecessor treatises (influencedBy / synthesizedFrom / refutedBy)
        self._link_treatise_lineage(genius, year, kg=kg)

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

        genius_dicts = [g.to_dict() for g in self.geniuses.values()]
        archived = list(getattr(self, "archived_treatises", []) or [])
        tree_nodes: dict[str, dict[str, Any]] = {}
        for td in archived + genius_dicts:
            if td.get("breakthrough_triggered") or td.get("active"):
                tree_nodes[td["agent_id"]] = td
        tree_edges: list[dict[str, Any]] = []
        seen_e: set[tuple[str, str, str]] = set()
        for td in tree_nodes.values():
            for ln in (td.get("parent_links") or []):
                if ln.get("from") in tree_nodes and ln.get("to") in tree_nodes:
                    key = (ln["from"], ln["to"], ln.get("relation", "influencedBy"))
                    if key not in seen_e:
                        seen_e.add(key)
                        tree_edges.append({
                            "from": ln["from"],
                            "to": ln["to"],
                            "relation": ln.get("relation", "influencedBy"),
                            "weight": ln.get("weight", 0.5),
                            "year": ln.get("year", td.get("breakthrough_year") or 0),
                        })

        return {
            "scale_counts": scale_counts,
            "unlocked_mechanisms": sorted(list(self.unlocked_mechanisms)),
            "effective_max_geniuses": int(getattr(self, "effective_max_geniuses", self.MAX_ACTIVE_GENIUSES)),
            "effective_max_orgs": int(getattr(self, "effective_max_orgs", self.MAX_ORGS)),
            "effective_tau_memory_years": float(getattr(self, "effective_tau_memory_years", self.TAU_MEMORY_YEARS)),
            "tradition_pair_counts": dict(getattr(self, "tradition_pair_counts", {}) or {}),
            "organizations": [o.to_dict() for o in self.organizations.values()],
            "geniuses": genius_dicts,
            "schools_of_thought": [s.to_dict() for s in self.schools.values()],
            "org_graph_edges": [
                {"from": u, "to": v, "relation": d.get("relation", "linked")}
                for u, v, d in self.org_graph.edges(data=True)
            ],
            "intellectual_edges": [
                {
                    "from": u,
                    "to": v,
                    "relation": d.get("relation", "influenced"),
                    "weight": d.get("weight", 1.0),
                    "year": d.get("year"),
                }
                for u, v, d in self.intellectual_graph.edges(data=True)
            ],
            "treatise_tree": {
                "relations": list(self.INTELLECTUAL_RELATIONS),
                "nodes": sorted(
                    list(tree_nodes.values()),
                    key=lambda x: (x.get("breakthrough_year") if x.get("breakthrough_year") is not None else 1e9, x.get("agent_id", "")),
                ),
                "edges": tree_edges,
            },
        }
