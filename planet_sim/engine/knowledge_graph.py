"""
planet_sim/engine/knowledge_graph.py
Planetary Semantic Knowledge Graph & Causal Event Provenance (rdflib).

Features:
  - Stores world history, entities, statutes, court rulings, technologies,
    wars, alliances, and disasters as RDF triples (Subject - Predicate - Object)
  - Assigns every epochal event an explicit event_id and links causal chains
    via SIM:causedBy / SIM:triggeredBy predicates
  - Supports instant causal lineage tracing from any news event back to its
    upstream physical or institutional causes, plus Turtle (.ttl) serialization
"""

import re
from engine.repo_loader import init_refinement_repos

init_refinement_repos()

from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, RDFS, XSD


SIM = Namespace("http://terraform.sandbox/ontology#")


class PlanetaryKnowledgeGraph:
    def __init__(self, states):
        self.graph = Graph()
        self.graph.bind("sim", SIM)
        self.graph.bind("rdf", RDF)
        self.graph.bind("rdfs", RDFS)

        self.event_counter = 0
        self.events_by_id = {}
        self.recent_causal_nodes = {}  # topic_key -> latest event_id

        # Register sovereign states & root planetary physical factors
        for s in states:
            s_uri = SIM[f"State_{s.id}"]
            self.graph.add((s_uri, RDF.type, SIM.SovereignPolity))
            self.graph.add((s_uri, RDFS.label, Literal(s.name)))

        for root_key, label in [
            ("legislative_majority", "Parliamentary Coalition Majority"),
            ("meme_pressure", "Cultural & Ideological Meme Pressure"),
            ("judicial_review", "Supreme Court Constitutional Review"),
            ("high_psi_crisis", "Turchin Structural Instability (PSI > 0.70)"),
            ("counter_elite_surge", "Counter-Elite Overproduction"),
            ("border_contagion", "Cross-Border Spatial Lag Spillover"),
            ("spatial_lag_psi", "Regional Instability Contagion (libpysal W)"),
            ("diplomatic_alignment", "Bilateral Ideological Convergence"),
            ("sea_level_rise", "Planetary Thermal Expansion & Ice Melt"),
            ("climate_shock", "Planetary Climate Anomaly"),
            ("technological_research", "Accumulated Scientific Output"),
            ("wealth_inequality_r_gt_g", "Capital Return Exceeding Wage Growth (r > g)"),
            ("light_lag_isolation", "Signal & Transit Latency Sovereignty Decay"),
            ("celss_scarcity", "Closed-Loop Life-Support & Biospheric Deficit"),
            ("surveillance_automation", "Algorithmic Surveillance & Automation Penetration"),
            ("kuhnian_paradigm_shift", "Kuhnian Epistemic Anomaly & Genius Synthesis"),
            ("sandpile_criticality", "Self-Organized Criticality & Tight-Coupled Network"),
            ("black_swan_tail_shock", "Heavy-Tailed Pareto Black Swan Disruption"),
            ("orbital_transfer_window", "Keplerian Hohmann & Brachistochrone Orbital Mechanics"),
            ("spacer_low_g_divergence", "Multi-Generational Microgravity Physiological Divergence"),
            ("telerobotic_displacement", "Tele-Robotic & Autonomous Drone Spacer Labor Conflict"),
            ("ip_commons_regime", "Intellectual Property Patent Enclosure vs. Open Commons"),
            ("tech_monoculture_hazard", "Scale-Coupled Technological Monoculture Failure Risk"),
            ("stranded_capital_shock", "Paradigm-Transition Stranded Capital Write-Down"),
            ("dual_use_proliferation", "Dual-Use Frontier Tech Proliferation Pressure"),
            ("doctrine_fork_divergence", "Cross-Lag Engineering Doctrine Speciation"),
            ("kessler_orbital_debris", "Low-Orbit Fragmentation Cascade & Strict Liability"),
            ("colonial_devolution_crisis", "Extraterritorial Charter Devolution & Secession Pressure"),
            ("dual_use_megastructure", "Dual-Use Mass Driver & Orbital Mirror Safeguard Treaty"),
            ("cislunar_k_factor_arbitrage", "Cis-Lunar ISRU Propellant Arbitrage (K-Factor < 1.0)"),
            ("launch_megastructure_amortization", "Dual Space Architecture Launch Megastructure Amortization"),
            ("radiator_waste_heat_ceiling", "Stefan-Boltzmann Vacuum Radiator Waste-Heat Ceiling"),
            ("chokepoint_monopoly_trustbust", "Anti-Chokepoint Open-Docking & Anti-Scrip Decree"),
            ("post_scarcity_black_market", "Post-Scarcity Positional Value Migration & Shadow Market"),
            ("constitutional_moment", "Constitutional Moment & Charter Transformation"),
            ("resource_scarcity", "Planetary Crustal & Critical Resource Scarcity"),
            ("isru_expansion", "In-Situ Resource Utilization & Off-World Extraction Expansion"),
            ("selectorate_coup", "Selectorate Loyalty-Norm Collapse & Palace Coup"),
            ("resource_curse_rent", "Unearned Resource Windfall & Kleptocratic Rent Capture"),
            ("cohabitation_crisis", "Dual-Executive Cohabitation / Divided-Government Deadlock"),
            ("imperial_extraction", "Core-Periphery Biophysical Extraction & Colonial Expansion"),
            ("overton_shift", "Overton Window Discourse Expansion or Contraction"),
            ("landmark_supersession", "Apex Court Landmark Precedent Supersession"),
            ("executive_constitutionalism", "Executive Legal Legitimacy Drag on Judicial Review"),
            ("crisis_ratchet", "Sticky Emergency Aggrandizement Ratchet (Rossiter)"),
            ("intergenerational_standing", "Intergenerational & Ecosystem Legal Standing (Stone/Oposa)"),
            ("global_market_federalism", "Monetary Union vs. Planetary Fiscal Redistribution Gap"),
        ]:
            uri = SIM[f"Factor_{root_key}"]
            self.graph.add((uri, RDF.type, SIM.CausalFactor))
            self.graph.add((uri, RDFS.label, Literal(label)))
            self.events_by_id[root_key] = {
                "event_id": root_key,
                "year": 0.0,
                "type": "root_factor",
                "severity": "minor",
                "msg": label,
                "causes": [],
            }

    def record_event(self, year, event_type, severity, msg, state_name=None, causes=None, metadata=None):
        """
        Inserts an epochal event into the RDF Knowledge Graph with explicit
        causal provenance links (`SIM:causedBy`). Returns assigned event_id.
        """
        self.event_counter += 1
        eid = f"evt_{self.event_counter}"
        ev_uri = SIM[eid]

        self.graph.add((ev_uri, RDF.type, SIM.EpochalEvent))
        self.graph.add((ev_uri, SIM.eventType, Literal(event_type)))
        self.graph.add((ev_uri, SIM.severity, Literal(severity)))
        self.graph.add((ev_uri, SIM.year, Literal(round(float(year), 1), datatype=XSD.float)))
        self.graph.add((ev_uri, RDFS.label, Literal(msg)))

        if state_name:
            self.graph.add((ev_uri, SIM.involvesPolity, Literal(state_name)))

        # Link causal lineage in RDF
        resolved_causes = []
        for c in (causes or []):
            # If c matches a recent dynamic event key, link to that specific event ID too
            mapped_id = self.recent_causal_nodes.get(c, c)
            resolved_causes.append(mapped_id)
            safe_frag = re.sub(r"[^A-Za-z0-9_]", "_", mapped_id)
            c_uri = SIM[safe_frag] if mapped_id.startswith("evt_") else SIM[f"Factor_{safe_frag}"]
            self.graph.add((ev_uri, SIM.causedBy, c_uri))

        # Register as most recent event of this type / state for downstream causality
        self.recent_causal_nodes[event_type] = eid
        if metadata and "statute_code" in metadata:
            code_key = f"statute_{metadata['statute_code']}"
            self.recent_causal_nodes[code_key] = eid
            self.graph.add((ev_uri, SIM.enactsStatute, Literal(metadata["statute_code"])))

        record = {
            "event_id": eid,
            "year": round(float(year), 1),
            "type": event_type,
            "severity": severity,
            "state_name": state_name,
            "msg": msg,
            "causes": resolved_causes,
        }
        self.events_by_id[eid] = record

        # Cap in-memory event cache AND prune oldest evt_* triples from RDF graph so multi-hour runs stay fast
        if len(self.events_by_id) > 600:
            oldest_keys = [k for k in self.events_by_id if k.startswith("evt_")][:100]
            for k in oldest_keys:
                self.events_by_id.pop(k, None)
                self.graph.remove((SIM[k], None, None))

        return eid

    def get_causal_lineage(self, event_id, max_depth=5):
        """
        Traverses RDF `SIM:causedBy` triples recursively to build a causal
        provenance tree for any clicked news event.
        """
        visited = set()

        def _build_node(eid, depth):
            node = self.events_by_id.get(eid)
            if not node:
                return {
                    "event_id": eid,
                    "year": 0.0,
                    "type": "factor",
                    "msg": eid.replace("_", " ").title(),
                    "parents": [],
                }
            if eid in visited or depth >= max_depth:
                return {
                    "event_id": eid,
                    "year": node["year"],
                    "type": node["type"],
                    "msg": node["msg"],
                    "parents": [],
                }
            visited.add(eid)
            parents = [_build_node(cid, depth + 1) for cid in node.get("causes", [])]
            return {
                "event_id": eid,
                "year": node["year"],
                "type": node["type"],
                "msg": node["msg"],
                "parents": parents,
            }

        return _build_node(event_id, 0)

    def get_summary(self):
        return {
            "triple_count": len(self.graph),
            "event_count": self.event_counter,
        }

    def export_turtle_preview(self, max_lines=35):
        ttl = self.graph.serialize(format="turtle")
        lines = ttl.splitlines()
        if len(lines) > max_lines:
            # Show prefixes + most recent lines
            header = [l for l in lines[:10] if l.startswith("@prefix")]
            tail = lines[-(max_lines - len(header)):]
            return "\n".join(header + ["", "# ... recent semantic triples ..."] + tail)
        return ttl
