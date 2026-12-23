"""
planet_sim/founding_lineages.py
20-Founder Lineage & Emergent Legend System (10 Males, 10 Females; Deterministic).

Seeds 20 distinct founding lineages (`L-01` .. `L-20`) at Year 0 with exact
population_exact = 20 (10 M, 10 F). Evolves lineage shares and member counts
continuously from planetary habitability, Turchin PSI stress, Real Wage (W),
and lineage traits (`engineering`, `stewardship`, `adaptation`, `dissent`,
`statecraft`, `scholarship`), and generates deduplicated emergent legends
when concrete simulation milestones or crises occur.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import numpy as np

try:
    from engine.repo_loader import init_refinement_repos
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos

init_refinement_repos()

from rdflib import Literal
from rdflib.namespace import RDF, RDFS, XSD


MALE_FOUNDER_NAMES: tuple[str, ...] = (
    "Tariq al-Mansur",
    "Kaelen Vance",
    "Kenji Takahashi",
    "Mateo Solis",
    "Ibrahim Diallo",
    "Soren Lindqvist",
    "Arjun Mehta",
    "Darius Okafor",
    "Rafael Montoya",
    "Nolan Thorne",
)

FEMALE_FOUNDER_NAMES: tuple[str, ...] = (
    "Amina al-Zahra",
    "Elena Rostova",
    "Mei-Ling Zhou",
    "Sofia Morales",
    "ZainabMensah",
    "Freya Lindholm",
    "Priya Nair",
    "Amara Nwosu",
    "Clara Mendoza",
    "Yael Ben-Ami",
)

TRAIT_POOL: tuple[str, ...] = (
    "engineering",
    "stewardship",
    "adaptation",
    "dissent",
    "statecraft",
    "scholarship",
)

POP_MILESTONES: tuple[tuple[int, str, str], ...] = (
    (100, "pop_100", "Century of Kin"),
    (1_000, "pop_1000", "The First Thousand"),
    (10_000, "pop_10000", "Ten-Thousand Strong"),
    (100_000, "pop_100000", "Arcology Multitude"),
    (1_000_000, "pop_1000000", "Planetary Million"),
)


@dataclass
class LegendEntry:
    year: float
    title: str
    trigger_event: str
    summary: str
    tone: str  # 'founding' | 'endurance' | 'schism' | 'prosperity'

    def to_dict(self) -> dict[str, Any]:
        return {
            "year": round(float(self.year), 1),
            "title": self.title,
            "trigger_event": self.trigger_event,
            "summary": self.summary,
            "tone": self.tone,
        }


@dataclass
class FoundingLineage:
    id: str
    founder_name: str
    founder_sex: str  # 'M' or 'F'
    founded_year: float = 0.0
    current_members: int = 1
    share: float = 0.05
    traits: list[str] = field(default_factory=list)
    notable_events: list[dict[str, Any]] = field(default_factory=list)
    legends: list[LegendEntry] = field(default_factory=list)
    triggered_keys: set[str] = field(default_factory=set)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "founder_name": self.founder_name,
            "founder_sex": self.founder_sex,
            "founded_year": round(float(self.founded_year), 1),
            "current_members": int(self.current_members),
            "share": round(float(self.share), 4),
            "traits": list(self.traits),
            "notable_events": list(self.notable_events[-8:]),
            "legends": [lg.to_dict() for lg in self.legends],
        }


class FoundingLineageEngine:
    """
    Tracks 20 deterministic founding lineages (`L-01`..`L-20`, 10 M / 10 F)
    and synthesizes deduplicated emergent legends from concrete simulation events.
    """

    def __init__(self, seed: int = 42, kg: Any | None = None):
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed + 2020)
        self.lineages: list[FoundingLineage] = []
        self.total_legends_created: int = 0
        self._global_pop_milestones_hit: set[int] = set()
        self._last_legend_year: float = -10.0
        self._last_habitat_k: float = 0.0

        self._seed_founders(kg=kg)

    def _seed_founders(self, kg: Any | None = None) -> None:
        males = list(MALE_FOUNDER_NAMES)
        females = list(FEMALE_FOUNDER_NAMES)
        self.rng.shuffle(males)
        self.rng.shuffle(females)

        # Interleave 10 M and 10 F cleanly -> L-01..L-20
        paired: list[tuple[str, str]] = []
        for i in range(10):
            paired.append((males[i], "M"))
            paired.append((females[i], "F"))

        for idx, (fname, sex) in enumerate(paired, start=1):
            lid = f"L-{idx:02d}"
            chosen_traits = [
                str(t)
                for t in self.rng.choice(TRAIT_POOL, size=2, replace=False)
            ]
            # Clean up any accidental missing space in female name
            clean_name = fname.replace("ZainabMensah", "Zainab Mensah")
            lin = FoundingLineage(
                id=lid,
                founder_name=clean_name,
                founder_sex=sex,
                founded_year=0.0,
                current_members=1,
                share=0.05,
                traits=chosen_traits,
                notable_events=[
                    {
                        "year": 0.0,
                        "type": "landing",
                        "summary": f"{clean_name} ({sex}) disembarked in the 20-founder landing cohort.",
                    }
                ],
                legends=[],
                triggered_keys=set(),
            )
            self.lineages.append(lin)

        if kg is not None:
            self.register_in_kg(kg)

    def register_in_kg(self, kg: Any) -> None:
        try:
            from engine.knowledge_graph import SIM
        except ImportError:
            from planet_sim.engine.knowledge_graph import SIM
        for lin in self.lineages:
            safe_id = re.sub(r"[^A-Za-z0-9_]", "_", lin.id)
            l_uri = SIM[f"Lineage_{safe_id}"]
            kg.graph.add((l_uri, RDF.type, SIM.FoundingLineage))
            kg.graph.add((l_uri, RDFS.label, Literal(f"{lin.id}: {lin.founder_name}")))
            kg.graph.add((l_uri, SIM.founderSex, Literal(lin.founder_sex)))

    def _allocate_members(self, total_population: float) -> None:
        total_int = max(0, int(round(float(total_population))))
        shares = np.array([max(1e-6, lin.share) for lin in self.lineages], dtype=float)
        shares /= shares.sum()

        exact = shares * total_int
        floored = np.floor(exact).astype(int)
        remainder = total_int - int(floored.sum())
        if remainder > 0:
            frac = exact - floored
            order = np.argsort(-frac)
            for idx in order[:remainder]:
                floored[idx] += 1

        for lin, sh, cnt in zip(self.lineages, shares, floored):
            lin.share = float(sh)
            lin.current_members = int(cnt)

    def _award_legend(
        self,
        lin: FoundingLineage,
        key: str,
        year: float,
        title: str,
        trigger_event: str,
        summary: str,
        tone: str,
        kg: Any | None = None,
    ) -> dict[str, Any] | None:
        if key in lin.triggered_keys:
            return None
        lin.triggered_keys.add(key)
        entry = LegendEntry(
            year=year,
            title=title,
            trigger_event=trigger_event,
            summary=summary,
            tone=tone,
        )
        lin.legends.append(entry)
        lin.notable_events.append({
            "year": round(float(year), 1),
            "type": trigger_event,
            "summary": title,
        })
        self.total_legends_created += 1

        if kg is not None:
            try:
                from engine.knowledge_graph import SIM
            except ImportError:
                from planet_sim.engine.knowledge_graph import SIM
            safe_lid = re.sub(r"[^A-Za-z0-9_]", "_", lin.id)
            safe_key = re.sub(r"[^A-Za-z0-9_]", "_", key)
            leg_uri = SIM[f"Legend_{safe_lid}_{safe_key}"]
            kg.graph.add((leg_uri, RDF.type, SIM.EmergentLegend))
            kg.graph.add((leg_uri, RDFS.label, Literal(title)))
            kg.graph.add((leg_uri, SIM.legendTone, Literal(tone)))
            kg.graph.add((leg_uri, SIM.year, Literal(round(float(year), 1), datatype=XSD.float)))
            kg.graph.add((SIM[f"Lineage_{safe_lid}"], SIM.hasLegend, leg_uri))

        return {
            "type": "lineage_legend",
            "severity": "major" if tone in ("schism", "founding") else "minor",
            "causes": ["meme_pressure"],
            "msg": f"Emergent Legend ({lin.id} {lin.founder_name}): '{title}' — {summary}",
        }

    def step(
        self,
        dt: float,
        year: float,
        population: float,
        psi: float,
        real_wage: float,
        habitability: float,
        temperature_k: float,
        oxygen: float,
        habitat_capacity: float,
        era_id: str = "outpost_pods",
        tech_unlocked: set[str] | None = None,
        kg: Any | None = None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if dt <= 0:
            self._allocate_members(population)
            return events

        unlocked = tech_unlocked or set()
        # 1. Evolve lineage shares from traits & planetary/social conditions
        cold_stress = max(0.0, (280.0 - float(temperature_k)) / 35.0)
        low_o2_stress = max(0.0, (0.15 - float(oxygen)) / 0.15)
        env_hardship = float(np.clip(0.5 * cold_stress + 0.5 * low_o2_stress, 0.0, 1.0))
        wage_surplus = float(max(0.0, float(real_wage) - 1.0))
        habitat_growth = (
            (float(habitat_capacity) - self._last_habitat_k) / max(1.0, self._last_habitat_k)
            if self._last_habitat_k > 0
            else 0.0
        )
        self._last_habitat_k = float(habitat_capacity)

        for lin in self.lineages:
            fitness = 0.0
            if "adaptation" in lin.traits:
                fitness += 0.018 * env_hardship
            if "stewardship" in lin.traits:
                fitness += 0.014 * (1.0 - float(habitability))
            if "engineering" in lin.traits:
                fitness += 0.022 * max(0.0, habitat_growth * 5.0 + 0.3 * (1.0 - float(habitability)))
            if "dissent" in lin.traits:
                fitness += 0.024 * max(0.0, float(psi) - 0.30) - 0.008 * wage_surplus
            if "statecraft" in lin.traits:
                fitness += 0.016 * wage_surplus - 0.010 * max(0.0, float(psi) - 0.55)
            if "scholarship" in lin.traits:
                fitness += 0.012 * (0.4 + wage_surplus)

            jitter = float(self.rng.normal(0.0, 0.004))
            lin.share = float(max(0.005, lin.share * (1.0 + (fitness + jitter) * min(1.0, dt))))

        self._allocate_members(population)

        # 2. Check concrete, deduplicated, era-appropriate Emergent Legend triggers
        pop_int = int(round(float(population)))

        # (a) Population milestones (100, 1,000, 10,000, 100,000, 1,000,000)
        for threshold, m_key, m_title in POP_MILESTONES:
            if pop_int >= threshold and threshold not in self._global_pop_milestones_hit:
                self._global_pop_milestones_hit.add(threshold)
                leader = max(self.lineages, key=lambda l: l.current_members)
                era_noun = (
                    "outpost pods" if era_id in ("outpost_pods", "domed_enclaves")
                    else ("settlements" if era_id == "chartered_settlement" else "cities")
                )
                ev = self._award_legend(
                    leader,
                    key=m_key,
                    year=year,
                    title=f"{m_title}: House of {leader.founder_name.split()[0]}",
                    trigger_event=f"population >= {threshold:,}",
                    summary=(
                        f"As the {era_noun} crossed {threshold:,} souls in Year {year:.0f}, "
                        f"lineage {leader.id} ({leader.current_members:,} members) led demographic growth."
                    ),
                    tone="founding" if threshold <= 1000 else "prosperity",
                    kg=kg,
                )
                if ev:
                    events.append(ev)

        # Rate-limit non-population legends so they remain meaningful & distinct
        if (year - self._last_legend_year) >= 8.0:
            # (b) First Pod Expansion / Fire & Thermal Mastery
            if ("fire" in unlocked or year >= 15.0) and not any("first_hearth" in l.triggered_keys for l in self.lineages):
                cands = [l for l in self.lineages if "first_hearth" not in l.triggered_keys]
                if cands:
                    chosen = max(
                        [l for l in cands if "engineering" in l.traits or "stewardship" in l.traits] or cands,
                        key=lambda l: l.current_members,
                    )
                    ev = self._award_legend(
                        chosen,
                        key="first_hearth",
                        year=year,
                        title=f"Keepers of the Landing Pods ({chosen.id})",
                        trigger_event="thermal_mastery" if "fire" in unlocked else f"year={year:.0f}",
                        summary=(
                            f"{chosen.founder_name}'s crew kept the starter landing pods sealed and heated, "
                            f"maintaining life-support through the earliest decades."
                        ),
                        tone="founding",
                        kg=kg,
                    )
                    if ev:
                        self._last_legend_year = float(year)
                        events.append(ev)

            # (c) Severe Cold / Vacuum Endurance Legend (once per world epoch)
            if (
                year >= 10.0
                and (temperature_k < 260.0 or oxygen < 0.05)
                and (year - self._last_legend_year) >= 12.0
                and not any("cryo_endurance" in l.triggered_keys for l in self.lineages)
            ):
                cands = [
                    l for l in self.lineages
                    if ("adaptation" in l.traits or "stewardship" in l.traits)
                    and "cryo_endurance" not in l.triggered_keys
                ]
                if cands:
                    chosen = max(cands, key=lambda l: l.current_members)
                    ev = self._award_legend(
                        chosen,
                        key="cryo_endurance",
                        year=year,
                        title=f"Keepers of the Long Frost ({chosen.id})",
                        trigger_event=f"T={temperature_k:.1f}K, O2={oxygen*100:.2f}%",
                        summary=(
                            f"Lineage {chosen.founder_name} endured {temperature_k - 273.15:.1f}°C exterior cold "
                            f"and {oxygen*100:.2f}% O2 inside the starter pods without seal failure."
                        ),
                        tone="endurance",
                        kg=kg,
                    )
                    if ev:
                        self._last_legend_year = float(year)
                        events.append(ev)

            # (d) Era-appropriate PSI Stress / Kin Split or Constitutional Dissent (at most once per era)
            psi_key = f"psi_survival_{era_id}"
            if (
                psi >= 0.42
                and (year - self._last_legend_year) >= 12.0
                and not any(psi_key in l.triggered_keys for l in self.lineages)
            ):
                cands = [l for l in self.lineages if psi_key not in l.triggered_keys]
                if cands:
                    dissent_cands = [l for l in cands if "dissent" in l.traits]
                    chosen = max(dissent_cands or cands, key=lambda l: l.current_members)
                    is_dissent = "dissent" in chosen.traits
                    if era_id in ("outpost_pods", "domed_enclaves"):
                        title = f"The {chosen.founder_name.split()[0]} Pod Split" if is_dissent else f"Oath of {chosen.id}"
                        desc = (
                            f"Under rising dome friction (PSI={psi:.2f}), {chosen.founder_name}'s kin sealed an independent pod wing."
                            if is_dissent
                            else f"Under habitat hardship (PSI={psi:.2f}), {chosen.founder_name}'s elders mediated rationing peace."
                        )
                    else:
                        title = f"The {chosen.founder_name.split()[0]} Remonstrance" if is_dissent else f"Bastion of {chosen.id}"
                        desc = (
                            f"Under severe structural stress (PSI={psi:.2f}), {chosen.founder_name}'s lineage led an assembly remonstrance."
                            if is_dissent
                            else f"Under severe structural stress (PSI={psi:.2f}), {chosen.founder_name}'s lineage held civic order intact."
                        )
                    ev = self._award_legend(
                        chosen,
                        key=psi_key,
                        year=year,
                        title=title,
                        trigger_event=f"PSI={psi:.2f}",
                        summary=desc,
                        tone="schism" if is_dissent else "endurance",
                        kg=kg,
                    )
                    if ev:
                        self._last_legend_year = float(year)
                        events.append(ev)

            # (e) Era-appropriate Surplus / Prosperity Legend (at most once per era)
            prosperity_key = f"habitat_prosperity_{era_id}"
            if (
                real_wage >= 1.18
                and (year - self._last_legend_year) >= 12.0
                and not any(prosperity_key in l.triggered_keys for l in self.lineages)
            ):
                cands = [
                    l for l in self.lineages
                    if ("engineering" in l.traits or "statecraft" in l.traits or "stewardship" in l.traits)
                    and prosperity_key not in l.triggered_keys
                ]
                if cands:
                    chosen = max(cands, key=lambda l: l.current_members)
                    if era_id in ("outpost_pods", "domed_enclaves"):
                        p_title = f"Builders of the First Domes ({chosen.id})"
                        p_sum = f"{chosen.founder_name}'s engineers expanded pressurized domes to {habitat_capacity:,.0f} berths (W={real_wage:.2f})."
                    else:
                        p_title = f"Commonwealth Prosperity ({chosen.id})"
                        p_sum = f"{chosen.founder_name}'s lineage expanded habitat & ecological infrastructure to {habitat_capacity:,.0f} capacity (W={real_wage:.2f})."
                    ev = self._award_legend(
                        chosen,
                        key=prosperity_key,
                        year=year,
                        title=p_title,
                        trigger_event=f"W={real_wage:.2f}, era={era_id}",
                        summary=p_sum,
                        tone="prosperity",
                        kg=kg,
                    )
                    if ev:
                        self._last_legend_year = float(year)
                        events.append(ev)

        return events

    def summary_dict(self) -> dict[str, Any]:
        male_founders = sum(1 for l in self.lineages if l.founder_sex == "M")
        female_founders = sum(1 for l in self.lineages if l.founder_sex == "F")
        total_members = sum(l.current_members for l in self.lineages)
        return {
            "founder_count": len(self.lineages),
            "male_founders": male_founders,
            "female_founders": female_founders,
            "total_members": total_members,
            "total_legends": self.total_legends_created,
            "lineages": [l.to_dict() for l in self.lineages],
        }
