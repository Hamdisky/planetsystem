"""
planet_sim/spacer_demographics.py
Interplanetary Migration Waves, Multi-Generational Low-Gravity Physiological
Divergence, and Tele-Robotics vs. Human Spacer Labor Politics
(100% Torch-Free, Zero-LLM).

Implements:
  1. Push-pull interplanetary migration waves modulated by homeworld Turchin
     instability (psi), crowding (N/K), real wages, off-world CELSS/EROI surplus,
     and Hohmann vs. brachistochrone orbital transfer costs.
  2. Multi-generational low-gravity physiological adaptation (< 0.65g bone/cardio
     remodeling & bio-adaptation), creating 1.0g return barriers to Homeworld and
     crystallizing distinct Spacer/Belter ethnogenesis & separatist identity.
  3. Political-economic friction between tele-operated/autonomous ISRU robotics
     and human spacer labor, feeding `r > g` automation surplus and algorithmic
     surveillance grievances directly into `ideology_dynamics.py` (`marxist` /
     `political_economy_inequality` and `critical_theory` / `critical_surveillance_tech`).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    from engine.repo_loader import init_refinement_repos
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos

init_refinement_repos()

from rdflib import Literal
from rdflib.namespace import RDF, RDFS


GENERATION_SPAN_YEARS: float = 24.0


@dataclass
class SpacerCohort:
    body_id: str
    gravity_g: float
    population: float
    offworld_born_share: float = 0.05        # [0, 1] native-born demographic fraction
    generations_elapsed: float = 0.0
    low_g_adaptation_index: float = 0.0      # [0, 1] physiological divergence from 1.0g baseline
    homeworld_return_barrier: float = 0.0    # [0, 1] physiological inability to tolerate 1.0g surface
    spacer_identity_salience: float = 0.05   # [0, 1] distinct Belter/Spacer political consciousness
    telerobotic_labor_share: float = 0.22    # [0.05, 0.94] drone/tele-op share of off-world production
    human_wage_premium: float = 1.25         # Off-world real wage relative to Homeworld W
    capital_share_r_gt_g: float = 0.28       # [0, 1] robotic capital rent capture vs. spacer wages
    labor_friction_index: float = 0.12       # [0, 1] automation + CELSS hazard class conflict
    annual_net_migrants: float = 0.0
    ethnogenesis_announced: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "body_id": self.body_id,
            "gravity_g": round(self.gravity_g, 3),
            "population": round(self.population, 0),
            "offworld_born_share": round(self.offworld_born_share, 3),
            "generations_elapsed": round(self.generations_elapsed, 2),
            "low_g_adaptation_index": round(self.low_g_adaptation_index, 3),
            "homeworld_return_barrier": round(self.homeworld_return_barrier, 3),
            "spacer_identity_salience": round(self.spacer_identity_salience, 3),
            "telerobotic_labor_share": round(self.telerobotic_labor_share, 3),
            "human_wage_premium": round(self.human_wage_premium, 3),
            "capital_share_r_gt_g": round(self.capital_share_r_gt_g, 3),
            "labor_friction_index": round(self.labor_friction_index, 3),
            "annual_net_migrants": round(self.annual_net_migrants, 1),
            "ethnogenesis_announced": self.ethnogenesis_announced,
        }


class SpacerDemographicsEngine:
    """
    Evolves interplanetary migration corridors, low-gravity physiological
    divergence across generations, and tele-robotic vs. human spacer labor
    conflict coupled to `IdeologyDynamicsEngine` and `CELSSThermodynamicsEngine`.
    """

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed + 6260)
        self.cohorts: dict[str, SpacerCohort] = {}
        self.migration_corridors: list[dict[str, Any]] = []
        self.cumulative_emigrants: float = 0.0
        self.strike_count: int = 0

        # Per-polity feedback modifiers exported to IdeologyDynamicsEngine
        self.r_minus_g_boost_by_state: dict[int, float] = {}
        self.surveillance_boost_by_state: dict[int, float] = {}
        self._strike_cooldown_yr: dict[str, float] = {}
        self._wave_cooldown_yr: float = -20.0

    def ensure_cohort(self, colony: Any, body: Any) -> SpacerCohort:
        bid = colony.body_id
        if bid not in self.cohorts:
            # High-radiation / microgravity outposts start with higher tele-robotic reliance
            init_robo = float(np.clip(0.20 + 0.35 * body.radiation_load + 0.15 * (1.0 - min(1.0, body.gravity_g)), 0.12, 0.72))
            self.cohorts[bid] = SpacerCohort(
                body_id=bid,
                gravity_g=float(body.gravity_g),
                population=float(colony.population),
                telerobotic_labor_share=init_robo,
            )
        return self.cohorts[bid]

    def step(
        self,
        dt: float,
        year: float,
        states: list[Any],
        solar_system: Any,
        celss_engine: Any,
        sdt_engine: Any,
        atmosphere: Any,
        tech_engine: Any,
        ideology_engine: Any | None = None,
        orgs_engine: Any | None = None,
        kg: Any | None = None,
        effective_k: float | None = None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if dt <= 0:
            return events

        self.r_minus_g_boost_by_state = {s.id: 0.0 for s in states}
        self.surveillance_boost_by_state = {s.id: 0.0 for s in states}
        self.migration_corridors = []

        if not solar_system.colonies:
            return events

        tech_unlocked: set[str] = set(tech_engine.unlocked)
        states_by_id = {s.id: s for s in states}

        # Homeworld push pressure: instability + crowding + climate discomfort + wage compression
        K_home = max(
            36.0,
            float(
                effective_k
                if effective_k is not None
                else atmosphere.carrying_capacity(
                    tech_engine.total_tech_level,
                    tech_unlocked=tech_engine.unlocked,
                )
            ),
        )
        crowding = float(np.clip(float(sdt_engine.N) / K_home, 0.0, 1.6))
        wage_squeeze = float(np.clip(1.25 - float(sdt_engine.W), 0.0, 1.0))
        climate_push = float(np.clip(1.0 - float(atmosphere.habitability), 0.0, 1.0))
        global_push = float(np.clip(0.35 * crowding + 0.30 * float(sdt_engine.psi) + 0.20 * wage_squeeze + 0.15 * climate_push, 0.05, 1.25))

        has_tether = "space_elev" in tech_unlocked or "orbital_mass_driver" in tech_unlocked
        has_ai = "ai" in tech_unlocked
        has_comp = "computers" in tech_unlocked or has_ai
        has_isru_tech = "robotic_isru" in tech_unlocked
        has_bioadapt = "low_g_bioadaptation" in tech_unlocked or "biotech" in tech_unlocked

        total_tick_migrants = 0.0

        for bid, colony in solar_system.colonies.items():
            body = solar_system.bodies[bid]
            cohort = self.ensure_cohort(colony, body)
            hab = celss_engine.habitats.get(bid)
            depot = celss_engine.depots.get(bid)
            tw = solar_system.homeworld_transfers.get(bid)
            sponsor = states_by_id.get(colony.sponsor_polity_id, states[0] if states else None)

            # ------------------------------------------------------------------
            # 1. Interplanetary Migration Corridor (Push-Pull + Orbital Delta-v)
            # ------------------------------------------------------------------
            scarcity = hab.scarcity_index if hab else 0.20
            eroi = hab.eroi if hab else 6.0
            dv_cost = tw.effective_dv_kms if tw else 12.0
            window_mult = (1.25 if tw.is_window_open else 0.55) if tw else 0.70
            tether_mult = 2.4 if has_tether else 1.0

            pull_score = float(
                np.clip(
                    (0.35 * min(1.5, eroi / 10.0) + 0.35 * (1.0 - scarcity) + 0.30 * body.metal_richness)
                    / (1.0 + 0.14 * dv_cost),
                    0.02,
                    1.2,
                )
            )

            # Net migration flow (persons/yr) bounded so Homeworld never drains unrealistically
            sponsor_pop = float(sponsor.population) if sponsor else float(sdt_engine.N) * 0.15
            max_annual_outflow = min(65_000.0, sponsor_pop * 0.0035)
            base_migrants_yr = (
                (420.0 + 0.042 * colony.population)
                * global_push
                * pull_score
                * window_mult
                * tether_mult
            )
            # If CELSS is in severe crisis, reverse migration / evacuation occurs
            if scarcity >= 0.68:
                migrants_dt = -min(colony.population * 0.06, 1_500.0) * dt
            else:
                migrants_dt = min(max_annual_outflow, base_migrants_yr) * dt

            # Natural off-world demographic growth with CELSS & Infrastructure Carrying Capacity K_colony
            # Prevents colonies from exploding to billions while Qamar is in the millions
            class_cap_base = {
                "terrestrial": 4.5e6,
                "moon": 6.5e5,
                "asteroid_belt": 3.5e5,
                "orbital_hub": 4.5e5,
                "lagrange_hub": 3.0e5,
            }.get(body.body_class, 4.0e5)
            if bid == "thurayya":
                class_cap_base = 8.0e6
            tech_scale_k = 1.0 + 0.95 * float(tech_engine.total_tech_level)
            infra_factor = 0.08 + 0.92 * (float(colony.infrastructure_level) ** 1.35)
            eroi_factor = max(0.35, min(1.6, eroi / 6.0))
            resource_factor = 0.55 + 0.45 * (0.5 * body.volatile_richness + 0.5 * body.metal_richness)
            # Couple major off-world capacity to macro civilization scale so colonies stay proportional to Qamar
            macro_prop_cap = max(80_000.0, float(sdt_engine.N) * (0.45 if bid == "thurayya" else (0.28 if body.body_class == "terrestrial" else 0.12)))
            k_colony = max(
                6_000.0,
                min(macro_prop_cap, class_cap_base * tech_scale_k * infra_factor * eroi_factor * resource_factor),
            )

            rad_dose = hab.effective_radiation_dose if hab else 0.15
            nat_growth_rate = float(np.clip(0.020 * (1.0 - scarcity) - 0.014 * rad_dose, -0.025, 0.026))
            old_pop = max(50.0, float(colony.population))
            n_frac_col = min(1.12, old_pop / k_colony)
            logistic_mult = (1.0 - n_frac_col) if n_frac_col <= 1.0 else (0.25 * (1.0 - n_frac_col))
            if migrants_dt > 0:
                migrants_dt *= max(0.0, min(1.0, (1.0 - 0.85 * n_frac_col)))

            births_dt = max(0.0, old_pop * max(0.004, 0.022 * (1.0 - 0.6 * scarcity)) * max(0.25, logistic_mult) * dt)
            net_nat_dt = old_pop * nat_growth_rate * logistic_mult * dt

            # Store K_colony on colony for per-planet Cliodynamics telemetry
            colony.carrying_capacity = round(k_colony, 0)

            offworld_born_pop = old_pop * cohort.offworld_born_share + births_dt
            if migrants_dt < 0:
                # Out-migrants proportionally include some native & recent arrivals
                offworld_born_pop = max(0.0, offworld_born_pop + migrants_dt * 0.35)

            new_pop = float(max(80.0, old_pop + migrants_dt + net_nat_dt))
            colony.population = new_pop
            cohort.population = new_pop
            cohort.annual_net_migrants = migrants_dt / dt
            cohort.offworld_born_share = float(np.clip(offworld_born_pop / new_pop, 0.02, 0.99))

            if migrants_dt > 0:
                actual_deduct = min(migrants_dt, max(0.0, float(sdt_engine.N) - 20.0))
                total_tick_migrants += actual_deduct
                self.cumulative_emigrants += actual_deduct
                # Deduct emigrants conservatively from macro Homeworld population (never inflate N)
                sdt_engine.N = float(max(20.0, float(sdt_engine.N) - actual_deduct))

            self.migration_corridors.append({
                "origin_polity_id": sponsor.id if sponsor else 0,
                "origin_polity_name": sponsor.name if sponsor else "Homeworld",
                "dest_body_id": bid,
                "dest_name": colony.name,
                "annual_migrants": round(cohort.annual_net_migrants, 1),
                "effective_dv_kms": round(dv_cost, 2),
                "pull_score": round(pull_score, 3),
            })

            if cohort.annual_net_migrants >= 4_500.0 and (year - self._wave_cooldown_yr) >= 10.0:
                self._wave_cooldown_yr = year
                events.append({
                    "type": "migration_wave",
                    "severity": "minor",
                    "state_id": sponsor.id if sponsor else 0,
                    "state_name": sponsor.name if sponsor else None,
                    "body_id": bid,
                    "causes": ["high_psi_crisis", "technological_research"],
                    "msg": (
                        f"Interplanetary Migration Wave: {cohort.annual_net_migrants:,.0f} settlers/yr "
                        f"embarking for {colony.name} (Delta-v={dv_cost:.1f} km/s, EROI={eroi:.1f})."
                    ),
                })

            # ------------------------------------------------------------------
            # 2. Multi-Generational Low-Gravity Physiological Divergence
            # ------------------------------------------------------------------
            cohort.generations_elapsed += dt / GENERATION_SPAN_YEARS
            low_g_deficit = max(0.0, 0.75 - float(body.gravity_g)) / 0.75  # 0 at >=0.75g, ~0.96 in microgravity

            # Bio-adaptation speeds healthy microgravity remodeling while slightly mitigating 1g fragility
            adapt_rate = 0.018 * low_g_deficit * (0.35 + 0.65 * cohort.offworld_born_share) * (1.30 if has_bioadapt else 1.0)
            # High Homeworld immigration dilutes cohort physiological divergence slightly
            immig_dilution = max(0.0, migrants_dt / max(100.0, new_pop)) * 0.45
            cohort.low_g_adaptation_index = float(
                np.clip(cohort.low_g_adaptation_index + adapt_rate * dt - immig_dilution, 0.0, 1.0)
            )

            med_mitigation = 0.16 if "low_g_bioadaptation" in tech_unlocked else (0.06 if "medicine" in tech_unlocked else 0.0)
            cohort.homeworld_return_barrier = float(
                np.clip(cohort.low_g_adaptation_index * (1.0 - min(0.95, body.gravity_g)) * 1.28 - med_mitigation, 0.0, 1.0)
            )

            tau = solar_system.get_light_lag_to_home(bid)
            tau_norm = float(np.clip(math.log1p(tau) / math.log1p(120.0), 0.0, 1.0))
            cohort.spacer_identity_salience = float(
                np.clip(
                    0.38 * cohort.offworld_born_share
                    + 0.34 * cohort.homeworld_return_barrier
                    + 0.28 * tau_norm,
                    0.02,
                    1.0,
                )
            )

            if not cohort.ethnogenesis_announced and cohort.spacer_identity_salience >= 0.48 and cohort.generations_elapsed >= 1.1:
                cohort.ethnogenesis_announced = True
                if kg is not None:
                    try:
                        from engine.knowledge_graph import SIM
                    except ImportError:
                        from planet_sim.engine.knowledge_graph import SIM
                    safe_b = re.sub(r"[^A-Za-z0-9_]", "_", bid)
                    c_uri = SIM[f"SpacerCohort_{safe_b}"]
                    kg.graph.add((c_uri, RDF.type, SIM.SpacerPopulation))
                    kg.graph.add((c_uri, RDFS.label, Literal(f"{colony.name} Low-G Spacer Cohort")))
                    kg.graph.add((c_uri, SIM.divergedOnBody, SIM[f"Body_{safe_b}"]))

                events.append({
                    "type": "spacer_divergence",
                    "severity": "major",
                    "state_id": sponsor.id if sponsor else 0,
                    "state_name": sponsor.name if sponsor else None,
                    "body_id": bid,
                    "causes": ["light_lag_isolation", "celss_scarcity"],
                    "msg": (
                        f"Low-G Spacer Ethnogenesis on {colony.name}: After {cohort.generations_elapsed:.1f} "
                        f"generations at {body.gravity_g:.2f}g ({cohort.offworld_born_share*100:.0f}% off-world born), "
                        f"1.0g return barrier reached {cohort.homeworld_return_barrier:.2f}—fueling distinct Spacer sovereignty demands!"
                    ),
                })

            # ------------------------------------------------------------------
            # 3. Tele-Robotics vs. Human Spacer Labor Politics (r > g & Surveillance)
            # ------------------------------------------------------------------
            # Real-time tele-operation from Homeworld decays with light-lag tau unless onboard AI is unlocked
            teleop_feasibility = 1.0 / (1.0 + 0.12 * tau) if not has_ai else 0.92
            syndicate_push = 0.0
            commons_brake = 0.0
            if orgs_engine is not None:
                for oid in colony.controlling_orgs:
                    org = orgs_engine.organizations.get(oid)
                    if not org:
                        continue
                    if org.archetype in ("capitalist_syndicate", "imperial_hegemon"):
                        syndicate_push += 0.10
                    elif org.archetype in ("commons_league", "religious_order"):
                        commons_brake += 0.08

            target_robo = (
                0.18
                + 0.24 * body.radiation_load
                + (0.16 if has_comp else 0.0)
                + (0.18 if has_isru_tech else 0.0)
                + (0.16 * teleop_feasibility if has_ai else 0.08 * teleop_feasibility)
                + syndicate_push
                - commons_brake
            )
            cohort.telerobotic_labor_share = float(
                cohort.telerobotic_labor_share
                + (np.clip(target_robo, 0.08, 0.93) - cohort.telerobotic_labor_share) * min(1.0, 0.22 * dt)
            )

            # High robotic share compresses human labor bargaining power while raising capital rents (r > g)
            scarcity_hazard_bonus = 0.35 * body.radiation_load + 0.25 * (1.0 - cohort.telerobotic_labor_share)
            cohort.human_wage_premium = float(
                np.clip(1.05 + scarcity_hazard_bonus - 0.45 * cohort.telerobotic_labor_share, 0.65, 1.95)
            )
            cohort.capital_share_r_gt_g = float(
                np.clip(0.20 + 0.68 * cohort.telerobotic_labor_share + 0.40 * syndicate_push - 0.35 * commons_brake, 0.05, 0.96)
            )
            cohort.labor_friction_index = float(
                np.clip(
                    0.42 * cohort.capital_share_r_gt_g
                    + 0.30 * scarcity
                    + 0.28 * cohort.spacer_identity_salience,
                    0.02,
                    1.0,
                )
            )

            # Export material pressure boosts to sponsor polity & IdeologyDynamicsEngine
            if sponsor is not None:
                self.r_minus_g_boost_by_state[sponsor.id] = max(
                    self.r_minus_g_boost_by_state.get(sponsor.id, 0.0),
                    round(0.32 * cohort.capital_share_r_gt_g, 4),
                )
                self.surveillance_boost_by_state[sponsor.id] = max(
                    self.surveillance_boost_by_state.get(sponsor.id, 0.0),
                    round(0.35 * cohort.telerobotic_labor_share, 4),
                )

                # Shift ideological faction support in sponsor polity toward Marxist & Critical Theory under automation friction
                if ideology_engine is not None and cohort.labor_friction_index >= 0.44:
                    factions = ideology_engine.polity_factions.get(sponsor.id, [])
                    for fac in factions:
                        if fac.tradition_key in ("marxist", "critical_theory", "postcolonial"):
                            fac.support_share = float(min(0.75, fac.support_share + 0.012 * cohort.labor_friction_index * dt))
                            if "orbital_guild_syndicalism" in fac.plastic_norms:
                                fac.plastic_norms["orbital_guild_syndicalism"] = float(
                                    min(1.0, fac.plastic_norms["orbital_guild_syndicalism"] + 0.03 * dt)
                                )
                            if "automation_displacement_levy" in fac.plastic_norms:
                                fac.plastic_norms["automation_displacement_levy"] = float(
                                    min(1.0, fac.plastic_norms["automation_displacement_levy"] + 0.03 * dt)
                                )
                    tot_sh = sum(f.support_share for f in factions) or 1.0
                    for fac in factions:
                        fac.support_share /= tot_sh

            # Check for Off-World Spacer Strike / Tele-Robotic Lockout
            last_strike = self._strike_cooldown_yr.get(bid, -50.0)
            if cohort.labor_friction_index >= 0.58 and (year - last_strike) >= 11.0:
                if self.rng.random() < 0.22 * min(2.0, dt):
                    self._strike_cooldown_yr[bid] = year
                    self.strike_count += 1
                    colony.local_instability = float(min(1.4, colony.local_instability + 0.22))
                    if depot is not None:
                        depot.propellant_lh2_lox_tons *= 0.85  # Strike halts depot loading
                    events.append({
                        "type": "spacer_labor_strike",
                        "severity": "major",
                        "state_id": sponsor.id if sponsor else 0,
                        "state_name": sponsor.name if sponsor else None,
                        "body_id": bid,
                        "causes": ["wealth_inequality_r_gt_g", "surveillance_automation"],
                        "msg": (
                            f"Spacer Labor & Drone Conflict on {colony.name}: Human habitat crews struck against "
                            f"{cohort.telerobotic_labor_share*100:.0f}% autonomous/tele-robotic displacement "
                            f"(r>g rent={cohort.capital_share_r_gt_g:.2f}), rallying Marxist & Anti-Surveillance blocs!"
                        ),
                    })

        return events

    def summary_dict(self) -> dict[str, Any]:
        total_spacers = sum(c.population for c in self.cohorts.values())
        avg_adapt = (
            float(np.mean([c.low_g_adaptation_index for c in self.cohorts.values()]))
            if self.cohorts
            else 0.0
        )
        avg_robo = (
            float(np.mean([c.telerobotic_labor_share for c in self.cohorts.values()]))
            if self.cohorts
            else 0.0
        )
        max_salience = max((c.spacer_identity_salience for c in self.cohorts.values()), default=0.0)
        return {
            "cohort_count": len(self.cohorts),
            "total_spacer_population": round(total_spacers, 0),
            "cumulative_emigrants": round(self.cumulative_emigrants, 0),
            "avg_low_g_adaptation": round(avg_adapt, 3),
            "avg_telerobotic_labor_share": round(avg_robo, 3),
            "max_spacer_identity_salience": round(max_salience, 3),
            "strike_count": self.strike_count,
            "cohorts": [c.to_dict() for c in self.cohorts.values()],
            "migration_corridors": list(self.migration_corridors),
        }
