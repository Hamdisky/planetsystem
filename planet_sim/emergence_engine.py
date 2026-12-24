"""
planet_sim/emergence_engine.py
Systems Theory, Allometric Scaling Laws, Coupling Cascades, Hysteresis,
Self-Organized Criticality (SOC), Epistemic Fog, & Black Swan Tail Shocks
(100% Torch-Free, Zero-LLM).

Implements:
  1. Sublinear Infrastructure Scaling (N^0.80) vs. Superlinear Governance &
     Coordination Friction (N^1.15).
  2. Tight-vs.-Loose Coupling Normal-Accident Cascade Propagation across a
     directed `networkx.DiGraph` of planetary & polity subsystems.
  3. Institutional Hysteresis (asymmetric emergency-power ratchets & crisis scars).
  4. Self-Organized Criticality (SOC) Sandpile Avalanches (Pareto-distributed).
  5. Epistemic Fog & Partial Visibility (distorted perceived telemetry vs. ground truth).
  6. Exogenous & Endogenous Black Swan Tail Events matched against `prior_embeddings/`
     for analogical corpus precedent retrieval and `rdflib` causal provenance.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

try:
    from engine.repo_loader import init_refinement_repos
    from prior_loader import PriorEmbeddingSpace, get_prior_space, normalize_vec
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos
    from planet_sim.prior_loader import PriorEmbeddingSpace, get_prior_space, normalize_vec

init_refinement_repos()

import networkx as nx
from rdflib import Literal
from rdflib.namespace import RDF, RDFS


SUBSYSTEM_SECTORS: tuple[str, ...] = (
    "EnergyGrid",
    "HydroCELSS",
    "TradeLogistics",
    "FiscalClearing",
    "ConstitutionalOrder",
    "OrbitalTelemetry",
)

BLACK_SWAN_CATALOG: dict[str, dict[str, Any]] = {
    # Exogenous / Physical-Orbital Tail Shocks
    "heliospheric_superstorm": {
        "category": "exogenous",
        "tradition_query": "science_cosmos_paradigms",
        "title": "Heliospheric Carrington-Class Superstorm",
        "desc": "Extreme coronal plasma flux saturated magnetospheric & orbital telemetry nodes.",
    },
    "kessler_orbital_cascade": {
        "category": "exogenous",
        "tradition_query": "critical_surveillance_tech",
        "title": "Kessler Orbital Debris Chain-Reaction",
        "desc": "Hypervelocity fragmentation wave severed low-orbit logistics and mirror control links.",
    },
    "deep_crustal_volatile_bonanza": {
        "category": "exogenous",
        "tradition_query": "political_economy_inequality",
        "title": "Sub-Crustal Volatile & Rare-Earth Bonanza",
        "desc": "Unexpected geothermal aquifer and clathrate rupture triggered a frontier resource boom.",
    },
    "extremophile_bloom_anomaly": {
        "category": "exogenous",
        "tradition_query": "science_cosmos_paradigms",
        "title": "Spontaneous Extremophile Albedo Bloom",
        "desc": "Mutated photosynthetic consortia rapidly colonized regolith basins, shifting O2 and albedo.",
    },
    # Endogenous / Institutional-Ideological Black Swans
    "constitutional_nullification_wave": {
        "category": "endogenous",
        "tradition_query": "constitutional_law",
        "title": "Coordinated Municipal Constitutional Nullification",
        "desc": "Regional assemblies simultaneously invoked constituent sovereignty to suspend central fiscal writs.",
    },
    "silent_orthodoxy_collapse": {
        "category": "endogenous",
        "tradition_query": "islamic_thought",
        "title": "Sudden Preference-Falsification Unraveling",
        "desc": "A seemingly impregnable ideological orthodoxy dissolved overnight as latent dissent went public.",
    },
    "autonomous_grid_general_strike": {
        "category": "endogenous",
        "tradition_query": "political_economy_inequality",
        "title": "Trans-Sectoral Logistics & Automation General Strike",
        "desc": "Synchronized work stoppages across transit and habitat maintenance paralyzed tight-coupled supply lines.",
    },
    "trans_border_prophetic_jubilee": {
        "category": "endogenous",
        "tradition_query": "postcolonial_decolonial",
        "title": "Trans-Border Debt Jubilee & Commons Awakening",
        "desc": "Charismatic moral-economy movement swept across borders demanding immediate debt cancellation.",
    },
}


@dataclass
class SystemScaleConfig:
    infra_exponent: float = 0.80          # Sublinear infrastructure scaling (< 1)
    gov_complexity_exp: float = 1.15      # Superlinear coordination/governance load (> 1)
    baseline_pop: float = 1_000_000.0     # Reference 1M polity scale
    critical_stress_threshold: float = 0.72
    black_swan_annual_prob: float = 0.018 # Rare tail shock probability per year
    hysteresis_onset_rate: float = 0.14   # Fast institutional ratchet during crisis
    hysteresis_decay_rate: float = 0.010  # Slow asymmetric decay post-crisis


@dataclass
class PolitySystemState:
    polity_id: int
    emergency_ratchet: float = 0.0        # [0, 1] residual emergency-decree centralization
    structural_trauma: float = 0.0        # [0, 1] collective memory of crisis/collapse
    epistemic_fog: float = 0.08           # [0, 1] partial visibility / signal distortion
    perceived_psi: float = 0.08
    perceived_habitability: float = 0.05
    infra_cost_factor: float = 1.0
    governance_load_factor: float = 1.0
    complexity_friction: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "polity_id": self.polity_id,
            "emergency_ratchet": round(self.emergency_ratchet, 3),
            "structural_trauma": round(self.structural_trauma, 3),
            "epistemic_fog": round(self.epistemic_fog, 3),
            "perceived_psi": round(self.perceived_psi, 3),
            "perceived_habitability": round(self.perceived_habitability, 3),
            "infra_cost_factor": round(self.infra_cost_factor, 3),
            "governance_load_factor": round(self.governance_load_factor, 3),
            "complexity_friction": round(self.complexity_friction, 3),
        }


def compute_scale_pressures(
    population: float,
    cfg: SystemScaleConfig = SystemScaleConfig(),
) -> dict[str, float]:
    """
    Computes sublinear infrastructure efficiency (N^0.80) vs. superlinear
    governance & coordination friction (N^1.15).
    """
    ratio = max(1e-3, float(population) / max(1.0, cfg.baseline_pop))
    infra_cost = float(ratio ** cfg.infra_exponent)
    gov_load = float(ratio ** cfg.gov_complexity_exp)
    per_capita_infra_saving = float(np.clip(1.0 - (infra_cost / max(ratio, 1e-3)), -0.25, 0.55))
    surplus_friction = float(max(0.0, gov_load - ratio))
    return {
        "pop_ratio": round(ratio, 4),
        "infra_cost_factor": round(infra_cost, 4),
        "per_capita_infra_efficiency": round(per_capita_infra_saving, 4),
        "governance_load_factor": round(gov_load, 4),
        "complexity_surplus_friction": round(surplus_friction, 4),
    }


class EmergenceEngine:
    """
    Systemic complexity engine orchestrating allometric scaling laws,
    tight-coupling NetworkX cascades, institutional hysteresis, SOC avalanches,
    epistemic fog, and Black Swan tail shocks.
    """

    def __init__(
        self,
        states: list[Any],
        prior_space: PriorEmbeddingSpace | None = None,
        cfg: SystemScaleConfig | None = None,
        seed: int = 42,
    ):
        self.cfg: SystemScaleConfig = cfg or SystemScaleConfig()
        self.prior: PriorEmbeddingSpace = prior_space or get_prior_space()
        self.rng = np.random.default_rng(seed + 1729)

        self.polity_states: dict[int, PolitySystemState] = {
            s.id: PolitySystemState(polity_id=s.id, perceived_psi=float(s.instability))
            for s in states
        }

        # Systemic coupling & normal-accident dependency graph
        self.dependency_graph = nx.DiGraph()
        self.coupling_tightness: float = 0.25
        self.sandpile_criticality: float = 0.12
        self.planetary_scale_metrics: dict[str, float] = compute_scale_pressures(
            sum(float(s.population) for s in states), self.cfg
        )

        self.avalanche_count: int = 0
        self.cascade_count: int = 0
        self.black_swan_count: int = 0
        self.recent_shocks: list[dict[str, Any]] = []

        self._build_dependency_graph(states)

    def _build_dependency_graph(self, states: list[Any]) -> None:
        self.dependency_graph.clear()
        # Planetary backbone nodes
        for sec in SUBSYSTEM_SECTORS:
            self.dependency_graph.add_node(f"global:{sec}", sector=sec, scope="global", health=1.0)

        # Intra-global tight couplings
        global_couplings = [
            ("global:EnergyGrid", "global:HydroCELSS", 0.65),
            ("global:EnergyGrid", "global:OrbitalTelemetry", 0.55),
            ("global:OrbitalTelemetry", "global:TradeLogistics", 0.60),
            ("global:TradeLogistics", "global:FiscalClearing", 0.70),
            ("global:FiscalClearing", "global:ConstitutionalOrder", 0.55),
            ("global:HydroCELSS", "global:ConstitutionalOrder", 0.60),
        ]
        for u, v, w in global_couplings:
            self.dependency_graph.add_edge(u, v, coupling=w)

        # Polity-level sector nodes coupled to global backbone
        for s in states:
            p_grid = f"polity:{s.id}:Grid"
            p_fisc = f"polity:{s.id}:Fiscal"
            p_order = f"polity:{s.id}:Order"
            self.dependency_graph.add_node(p_grid, polity_id=s.id, sector="EnergyGrid", health=1.0)
            self.dependency_graph.add_node(p_fisc, polity_id=s.id, sector="FiscalClearing", health=1.0)
            self.dependency_graph.add_node(p_order, polity_id=s.id, sector="ConstitutionalOrder", health=1.0)

            self.dependency_graph.add_edge("global:EnergyGrid", p_grid, coupling=0.50)
            self.dependency_graph.add_edge("global:TradeLogistics", p_fisc, coupling=0.55)
            self.dependency_graph.add_edge(p_grid, p_fisc, coupling=0.60)
            self.dependency_graph.add_edge(p_fisc, p_order, coupling=0.65)
            self.dependency_graph.add_edge(p_order, "global:ConstitutionalOrder", coupling=0.35)

    def _propagate_normal_accident_cascade(
        self,
        origin_node: str,
        initial_severity: float,
        states: list[Any],
    ) -> list[str]:
        """
        Propagates a Perrow normal-accident cascade through `self.dependency_graph`
        when coupling_tightness is high. Returns list of impacted node IDs.
        """
        if not self.dependency_graph.has_node(origin_node):
            return []
        impacted = [origin_node]
        queue = [(origin_node, initial_severity)]
        visited = {origin_node}
        states_by_id = {s.id: s for s in states}

        while queue and len(impacted) < 10:
            curr, sev = queue.pop(0)
            self.dependency_graph.nodes[curr]["health"] = float(
                max(0.15, self.dependency_graph.nodes[curr].get("health", 1.0) - 0.35 * sev)
            )
            p_id = self.dependency_graph.nodes[curr].get("polity_id")
            if p_id is not None and p_id in states_by_id:
                states_by_id[p_id].instability = float(
                    min(1.5, states_by_id[p_id].instability + 0.08 * sev)
                )

            for _, nbr, edata in self.dependency_graph.out_edges(curr, data=True):
                if nbr in visited:
                    continue
                edge_c = float(edata.get("coupling", 0.5))
                trans_prob = min(0.92, edge_c * self.coupling_tightness * (0.65 + 0.55 * sev))
                if self.rng.random() < trans_prob:
                    visited.add(nbr)
                    impacted.append(nbr)
                    queue.append((nbr, sev * 0.78))

        return impacted

    def step(
        self,
        dt: float,
        year: float,
        states: list[Any],
        atmosphere: Any,
        sdt_engine: Any,
        tech_engine: Any,
        ideology_engine: Any | None = None,
        orgs_engine: Any | None = None,
        institutions_mgr: Any | None = None,
        kg: Any | None = None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if dt <= 0:
            return events

        # ------------------------------------------------------------------
        # 1. Allometric Scaling Laws (Planetary & Per-Polity)
        # ------------------------------------------------------------------
        self.planetary_scale_metrics = compute_scale_pressures(float(sdt_engine.N), self.cfg)
        tech_progress = tech_engine.progress_fraction()
        has_computers = "computers" in tech_engine.unlocked or "ai" in tech_engine.unlocked

        # Recover subsystem health gradually
        for n_id in self.dependency_graph.nodes():
            h = float(self.dependency_graph.nodes[n_id].get("health", 1.0))
            self.dependency_graph.nodes[n_id]["health"] = min(1.0, h + 0.06 * dt)

        # Compute systemic coupling tightness: automation & urbanization tighten coupling;
        # decentralized autonomy & fiscal reserves provide slack/buffers
        avg_dev = float(np.mean([s.development for s in states])) if states else 0.2
        fiscal_slack = min(1.0, float(sdt_engine.S) / 3.0)
        avg_autonomy = 0.0
        if ideology_engine:
            aut_vals = [
                -f.axes["autonomy_vs_centralism"]
                for flist in ideology_engine.polity_factions.values()
                for f in flist
            ]
            if aut_vals:
                avg_autonomy = float(np.mean(aut_vals))

        mono_hazard = float(getattr(tech_engine, "monoculture_hazard", 0.0))
        self.coupling_tightness = float(
            np.clip(
                0.28 + 0.42 * avg_dev + 0.25 * tech_progress + 0.22 * mono_hazard - 0.16 * fiscal_slack - 0.12 * max(0.0, avg_autonomy),
                0.12,
                0.98,
            )
        )

        # ------------------------------------------------------------------
        # 2. Per-Polity Scaling Friction, Hysteresis Ratchet, & Epistemic Fog
        # ------------------------------------------------------------------
        max_effective_stress = 0.0

        for s in states:
            ps = self.polity_states.setdefault(
                s.id, PolitySystemState(polity_id=s.id, perceived_psi=float(s.instability))
            )
            sc = compute_scale_pressures(float(s.population), self.cfg)
            ps.infra_cost_factor = sc["infra_cost_factor"]
            ps.governance_load_factor = sc["governance_load_factor"]

            # Computing & rule of law mitigate superlinear coordination friction
            rol = (
                institutions_mgr.systems[s.id].rule_of_law_index()
                if (institutions_mgr and s.id in institutions_mgr.systems)
                else 0.5
            )
            mitigation = 1.0 - (0.30 * rol + (0.25 if has_computers else 0.0))
            ps.complexity_friction = float(
                max(0.0, 0.06 * np.log1p(sc["complexity_surplus_friction"]) * max(0.2, mitigation))
            )

            # Sublinear infrastructure bonus subtly aids fiscal/development capacity
            infra_bonus = 0.015 * sc["per_capita_infra_efficiency"] * dt
            s.development = float(min(1.0, s.development + max(0.0, infra_bonus)))

            # Apply superlinear governance complexity friction to local instability
            s.instability = float(np.clip(s.instability + 0.012 * ps.complexity_friction * dt, 0.0, 1.5))

            # Institutional Hysteresis: fast onset when psi > 0.58, slow decay otherwise
            if s.instability > 0.58:
                ps.emergency_ratchet = float(
                    min(1.0, ps.emergency_ratchet + self.cfg.hysteresis_onset_rate * (s.instability - 0.50) * dt)
                )
                ps.structural_trauma = float(
                    min(1.0, ps.structural_trauma + 0.08 * s.instability * dt)
                )
            else:
                ps.emergency_ratchet = float(
                    max(0.0, ps.emergency_ratchet - self.cfg.hysteresis_decay_rate * dt)
                )
                ps.structural_trauma = float(
                    max(0.0, ps.structural_trauma - 0.006 * dt)
                )

            # Hysteresis feedback: lingering emergency decrees keep baseline floor on tension
            if ps.emergency_ratchet > 0.35:
                s.instability = float(max(s.instability, 0.12 + 0.18 * ps.emergency_ratchet))

            # Epistemic Fog: light-lag + emergency censorship + complexity overload
            org_lag = 0.0
            if orgs_engine:
                lags = [
                    o.max_light_lag_min
                    for o in orgs_engine.organizations.values()
                    if s.id in o.presence_states
                ]
                if lags:
                    org_lag = max(lags)

            ps.epistemic_fog = float(
                np.clip(
                    0.05
                    + 0.25 * ps.emergency_ratchet
                    + 0.18 * min(1.0, ps.complexity_friction)
                    + 0.20 * min(1.0, np.log1p(org_lag) / 3.0)
                    - (0.08 if has_computers else 0.0),
                    0.02,
                    0.85,
                )
            )
            noise_psi = float(self.rng.normal(0.0, ps.epistemic_fog * 0.18))
            noise_hab = float(self.rng.normal(0.0, ps.epistemic_fog * 0.12))
            ps.perceived_psi = float(np.clip(s.instability + noise_psi, 0.0, 1.5))
            ps.perceived_habitability = float(np.clip(atmosphere.habitability + noise_hab, 0.0, 1.0))

            max_effective_stress = max(max_effective_stress, s.instability + 0.20 * ps.complexity_friction)

        # ------------------------------------------------------------------
        # 3. Self-Organized Criticality (SOC) Sandpile & Normal-Accident Cascades
        # ------------------------------------------------------------------
        e_base = max(2.0, 0.0085 * float(getattr(sdt_engine, "N", 20.0)))
        ineq_driver = max(0.0, (float(sdt_engine.E) / e_base) - float(sdt_engine.W)) * 0.015
        self.sandpile_criticality = float(
            np.clip(
                self.sandpile_criticality
                + (0.012 * max_effective_stress + ineq_driver + 0.01 * self.coupling_tightness - 0.008) * dt,
                0.0,
                1.5,
            )
        )

        if self.sandpile_criticality >= self.cfg.critical_stress_threshold:
            over = self.sandpile_criticality - self.cfg.critical_stress_threshold
            trig_p = min(0.85, (0.18 + 1.2 * over) * min(2.0, dt))
            if self.rng.random() < trig_p:
                self.avalanche_count += 1
                raw_mag = float(self.rng.pareto(a=1.85))
                avalanche_mag = float(np.clip(0.20 + 0.22 * raw_mag, 0.20, 0.95))
                # Sandpile relaxation after avalanche
                self.sandpile_criticality = float(max(0.12, self.sandpile_criticality - 0.48 * avalanche_mag))

                origin_s = states[int(self.rng.integers(0, len(states)))]
                origin_node = f"polity:{origin_s.id}:Grid" if self.coupling_tightness > 0.52 else f"polity:{origin_s.id}:Fiscal"
                cascaded_nodes = self._propagate_normal_accident_cascade(origin_node, avalanche_mag, states)
                if len(cascaded_nodes) > 1:
                    self.cascade_count += 1

                # Analogical precedent lookup from 21,000-chunk library
                q_vec = self.prior.get_tradition_centroid("political_economy_inequality")
                top_c = self.prior.top_matching_concepts(q_vec, top_k=1)
                c_ref = top_c[0] if top_c else None

                shock_rec = {
                    "year": round(float(year), 1),
                    "kind": "soc_avalanche",
                    "magnitude": round(avalanche_mag, 3),
                    "cascaded_nodes": cascaded_nodes,
                    "origin_polity": origin_s.name,
                    "analogical_concept": c_ref,
                }
                self._record_shock(shock_rec)

                if kg is not None:
                    from engine.knowledge_graph import SIM
                    a_uri = SIM[f"Avalanche_{self.avalanche_count}"]
                    kg.graph.add((a_uri, RDF.type, SIM.CriticalityAvalanche))
                    kg.graph.add((a_uri, RDFS.label, Literal(f"SOC Cascade from {origin_node} ({len(cascaded_nodes)} nodes)")))

                sev = "critical" if avalanche_mag >= 0.55 or len(cascaded_nodes) >= 4 else "major"
                events.append({
                    "type": "cascade",
                    "severity": sev,
                    "state_id": origin_s.id,
                    "state_name": origin_s.name,
                    "causes": ["high_psi_crisis", "spatial_lag_psi"],
                    "msg": (
                        f"Criticality Cascade ({len(cascaded_nodes)} nodes, mag {avalanche_mag:.2f})! "
                        f"Tight-coupled fault in {origin_s.name} rippled across {', '.join(cascaded_nodes[:3])}."
                    ),
                })

        # ------------------------------------------------------------------
        # 4. Rare Black Swan Tail Shocks (Exogenous & Endogenous)
        # ------------------------------------------------------------------
        bs_prob = 1.0 - ((1.0 - self.cfg.black_swan_annual_prob) ** min(5.0, dt))
        if self.rng.random() < bs_prob:
            ev_bs = self._trigger_black_swan(
                year, states, atmosphere, sdt_engine, ideology_engine, kg
            )
            events.append(ev_bs)

        return events

    def _trigger_black_swan(
        self,
        year: float,
        states: list[Any],
        atmosphere: Any,
        sdt_engine: Any,
        ideology_engine: Any | None,
        kg: Any | None,
    ) -> dict[str, Any]:
        self.black_swan_count += 1
        swan_key = str(self.rng.choice(list(BLACK_SWAN_CATALOG.keys())))
        spec = BLACK_SWAN_CATALOG[swan_key]
        severity_val = float(np.clip((self.rng.pareto(a=1.45) + 1.0) * 0.28, 0.25, 1.0))
        epicenter = states[int(self.rng.integers(0, len(states)))]

        # Concrete physical / institutional effects
        if swan_key == "heliospheric_superstorm":
            sdt_engine.psi = float(min(1.5, sdt_engine.psi + 0.14 * severity_val))
            self._propagate_normal_accident_cascade("global:OrbitalTelemetry", severity_val, states)
        elif swan_key == "kessler_orbital_cascade":
            sdt_engine.S = float(max(0.1, sdt_engine.S * (1.0 - 0.18 * severity_val)))
            self._propagate_normal_accident_cascade("global:TradeLogistics", severity_val, states)
        elif swan_key == "deep_crustal_volatile_bonanza":
            atmosphere.water_liquid = float(min(1.0, atmosphere.water_liquid + 0.06 * severity_val))
            sdt_engine.S = float(min(10.0, sdt_engine.S + 0.85 * severity_val))
        elif swan_key == "extremophile_bloom_anomaly":
            atmosphere.biomass = float(min(1.0, atmosphere.biomass + 0.08 * severity_val))
            atmosphere.oxygen = float(min(0.40, atmosphere.oxygen + 0.018 * severity_val))
        elif swan_key == "constitutional_nullification_wave":
            epicenter.instability = float(min(1.5, epicenter.instability + 0.24 * severity_val))
            epi_ps = self.polity_states.setdefault(
                epicenter.id, PolitySystemState(polity_id=epicenter.id, perceived_psi=float(epicenter.instability))
            )
            epi_ps.emergency_ratchet = float(
                min(1.0, epi_ps.emergency_ratchet + 0.30)
            )
        elif swan_key == "silent_orthodoxy_collapse":
            if ideology_engine:
                ideology_engine.inject_paradigm_attractor(
                    epicenter.id,
                    self.prior.get_tradition_centroid("critical_surveillance_tech"),
                    {"orthodoxy_vs_syncretism": +0.55, "institutional_order_vs_critical_rupture": +0.45},
                    pull_strength=0.25,
                )
        elif swan_key == "autonomous_grid_general_strike":
            sdt_engine.W = float(min(3.0, sdt_engine.W + 0.12 * severity_val))
            self._propagate_normal_accident_cascade(f"polity:{epicenter.id}:Grid", severity_val, states)
        elif swan_key == "trans_border_prophetic_jubilee":
            sdt_engine.W = float(min(3.0, sdt_engine.W + 0.15 * severity_val))
            sdt_engine.psi = float(max(0.02, sdt_engine.psi - 0.12 * severity_val))
            if ideology_engine:
                ideology_engine.inject_paradigm_attractor(
                    epicenter.id,
                    self.prior.get_tradition_centroid("postcolonial_decolonial"),
                    {"commons_vs_enclosure": -0.50, "social_solidarity_vs_individualism": -0.45},
                    pull_strength=0.22,
                )

        # Retrieve analogical precedent from 21,000-chunk library
        q_vec = self.prior.get_tradition_centroid(spec["tradition_query"])
        matches = self.prior.top_matching_concepts(q_vec, top_k=2, tradition_filter=spec["tradition_query"])
        best_match = matches[0] if matches else None

        rec = {
            "year": round(float(year), 1),
            "kind": "black_swan",
            "swan_key": swan_key,
            "category": spec["category"],
            "title": spec["title"],
            "magnitude": round(severity_val, 3),
            "origin_polity": epicenter.name,
            "analogical_concept": best_match,
        }
        self._record_shock(rec)

        if kg is not None:
            from engine.knowledge_graph import SIM
            bs_uri = SIM[f"BlackSwan_{self.black_swan_count}"]
            kg.graph.add((bs_uri, RDF.type, SIM.BlackSwanEvent))
            kg.graph.add((bs_uri, RDFS.label, Literal(f"{spec['title']} (mag {severity_val:.2f})")))
            if best_match:
                kg.graph.add((bs_uri, SIM.analogicalConcept, Literal(best_match["id"])))

        cite = f" [Analogical Corpus Precedent: {best_match['id']}]" if best_match else ""
        return {
            "type": "black_swan",
            "severity": "critical",
            "state_id": epicenter.id,
            "state_name": epicenter.name,
            "causes": ["climate_shock" if spec["category"] == "exogenous" else "high_psi_crisis"],
            "msg": f"BLACK SWAN ({spec['category'].upper()}): {spec['title']} in {epicenter.name} (mag {severity_val:.2f}) — {spec['desc']}{cite}",
        }

    def _record_shock(self, rec: dict[str, Any]) -> None:
        self.recent_shocks.insert(0, rec)
        if len(self.recent_shocks) > 25:
            self.recent_shocks.pop()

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

    def summary_dict(self) -> dict[str, Any]:
        global_nodes = [
            {
                "node": n,
                "sector": d.get("sector", ""),
                "health": round(float(d.get("health", 1.0)), 3),
            }
            for n, d in self.dependency_graph.nodes(data=True)
            if d.get("scope") == "global"
        ]
        return {
            "scaling_exponents": {
                "infra_sublinear": self.cfg.infra_exponent,
                "governance_superlinear": self.cfg.gov_complexity_exp,
            },
            "planetary_scaling": self.planetary_scale_metrics,
            "coupling_tightness": round(self.coupling_tightness, 3),
            "sandpile_criticality": round(self.sandpile_criticality, 3),
            "critical_threshold": self.cfg.critical_stress_threshold,
            "avalanche_count": self.avalanche_count,
            "cascade_count": self.cascade_count,
            "black_swan_count": self.black_swan_count,
            "global_sector_health": global_nodes,
            "polities": {str(pid): ps.to_dict() for pid, ps in self.polity_states.items()},
            "recent_shocks": list(self.recent_shocks[:10]),
        }
