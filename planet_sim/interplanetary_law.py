"""
planet_sim/interplanetary_law.py
Interplanetary Constitutional Law, Colonial Devolution Charters, Overlapping
Jurisdictional Pluralism, Forum-Shopping, Z3/SAT Ultra Vires Review, Orbital
Kessler Debris Liability, and Dual-Use Megastructure Treaties
(100% Torch-Free, Zero-LLM).

Implements:
  1. Colonial Devolution Charters (`crown_viceroyalty` / `corporate_concession`
     -> `devolved_commonwealth` -> `plurinational_federation` -> `sovereign_republic`),
     responding to light-lag sovereignty decay (tau), low-g Spacer identity, and
     metropolitan extraction tariffs.
  2. Overlapping Legal Jurisdictions on the same celestial body:
       - `territorial_charter`      (Metropolitan State Writ)
       - `corporate_concession`     (Chartered Syndicate Free-Zone)
       - `plurinational_assembly`   (Autonomous Spacer / Pluriversal Council)
       - `waqf_commons_trusteeship` (Inalienable Amanah / Waqf Life-Support Commons)
     with active organizational forum-shopping (`orgs_and_geniuses.py`).
  3. Z3 / SymPy DPLL SAT `ultra vires` constitutional litigation adjudicating
     conflicts between terrestrial property/debt writs and off-world CELSS
     commons, light-lag representation rights, and surveillance prohibitions.
  4. Orbital Kessler Debris Index & Strict Liability Convention coupled to
     `emergence_engine.py` (`global:OrbitalTelemetry` cascades).
  5. Dual-Use Infrastructure Treaties governing electromagnetic mass drivers and
     L1 solar mirror / beamed-power arrays (kinetic & thermal weapon safeguards).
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
        from sympy.logic.boolalg import And, Not, Or
        from sympy.logic.inference import satisfiable
        _HAS_SYMPY_SAT = True
    except Exception:
        _HAS_SYMPY_SAT = False


JURISDICTION_TYPES: tuple[str, ...] = (
    "territorial_charter",
    "corporate_concession",
    "plurinational_assembly",
    "waqf_commons_trusteeship",
)

CHARTER_TYPES: tuple[str, ...] = (
    "corporate_concession",
    "crown_viceroyalty",
    "devolved_commonwealth",
    "plurinational_federation",
    "sovereign_republic",
)


# =============================================================================
# 1. Z3 / SymPy SAT Extraterritorial Ultra Vires & Dual-Use Treaty Verifiers
# =============================================================================

def verify_extraterritorial_writ_sat(
    writ_type: str,
    waqf_commons_active: bool,
    plurinational_active: bool,
    surveillance_ban_locked: bool,
    high_light_lag: bool,
) -> tuple[bool, str, str]:
    """
    Formal SAT/SMT adjudication of whether an extraterritorial metropolitan or
    syndicate writ is legally valid (`True`) or *ultra vires* (`False`) on a
    pluralist off-world body.

    Returns: `(is_admissible, doctrine_citation, solver_backend)`.
    """
    writ_encloses_celss = writ_type == "celss_lien_enclosure"
    writ_unrepresented_tariff = writ_type == "extractive_metropolitan_tariff"
    writ_panoptic_telemetry = writ_type == "biometric_ration_telemetry"

    if _HAS_Z3:
        backend = "z3"
        s = _z3.Solver()
        w_celss, w_tar, w_pan = _z3.Bools("w_celss w_tar w_pan")
        j_waqf, j_plur, j_surv, h_lag = _z3.Bools("j_waqf j_plur j_surv h_lag")

        s.add(w_celss == writ_encloses_celss)
        s.add(w_tar == writ_unrepresented_tariff)
        s.add(w_pan == writ_panoptic_telemetry)
        s.add(j_waqf == waqf_commons_active)
        s.add(j_plur == plurinational_active)
        s.add(j_surv == surveillance_ban_locked)
        s.add(h_lag == high_light_lag)

        # Fundamental Interplanetary Basic-Structure Axioms:
        # 1. Breathable O2/H2O under Waqf/Amanah commons cannot be enclosed or metered for debt
        s.add(_z3.Not(_z3.And(j_waqf, w_celss)))
        # 2. High light-lag (>12 min) colonies with plurinational charters bar unrepresented tariffs
        s.add(_z3.Not(_z3.And(j_plur, h_lag, w_tar)))
        # 3. Entrenched anti-surveillance rights bar panoptic ration telemetry
        s.add(_z3.Not(_z3.And(j_surv, w_pan)))

        admissible = (s.check() == _z3.sat)
    elif _HAS_SYMPY_SAT:
        backend = "sympy_dpll_sat"
        w_celss, w_tar, w_pan, j_waqf, j_plur, j_surv, h_lag = symbols(
            "w_celss w_tar w_pan j_waqf j_plur j_surv h_lag"
        )
        f = And(
            w_celss if writ_encloses_celss else Not(w_celss),
            w_tar if writ_unrepresented_tariff else Not(w_tar),
            w_pan if writ_panoptic_telemetry else Not(w_pan),
            j_waqf if waqf_commons_active else Not(j_waqf),
            j_plur if plurinational_active else Not(j_plur),
            j_surv if surveillance_ban_locked else Not(j_surv),
            h_lag if high_light_lag else Not(h_lag),
            Not(And(j_waqf, w_celss)),
            Not(And(j_plur, h_lag, w_tar)),
            Not(And(j_surv, w_pan)),
        )
        admissible = bool(satisfiable(f))
    else:
        backend = "boolean_fallback"
        admissible = not (
            (waqf_commons_active and writ_encloses_celss)
            or (plurinational_active and high_light_lag and writ_unrepresented_tariff)
            or (surveillance_ban_locked and writ_panoptic_telemetry)
        )

    if not admissible:
        if writ_encloses_celss:
            reason = "ULTRA VIRES: Violates Amanah/Waqf Inalienable Life-Support Commons Doctrine (O2/H2O non-seizable)."
        elif writ_unrepresented_tariff:
            reason = "ULTRA VIRES: Nullified under Light-Lag Asynchronous Representation & Plurinational Autonomy Principle."
        else:
            reason = "ULTRA VIRES: Violates Constitutional Prohibition on Panoptic Habitat Telemetry."
    else:
        reason = "UPHELD: Extraterritorial writ consistent with active colonial charter."

    return admissible, reason, backend


def verify_dual_use_safeguard_sat(
    has_kinetic_vector_interlock: bool,
    has_multilateral_telemetry_escrow: bool,
    active_hostilities: bool,
) -> tuple[bool, str]:
    """
    Verifies whether dual-use orbital mass drivers & L1 mirror arrays satisfy
    non-weaponization safeguards under the Celestial Dual-Use Infrastructure Treaty.
    """
    if _HAS_Z3:
        s = _z3.Solver()
        interlock, escrow, war = _z3.Bools("interlock escrow war")
        s.add(interlock == has_kinetic_vector_interlock)
        s.add(escrow == has_multilateral_telemetry_escrow)
        s.add(war == active_hostilities)
        s.add(interlock)
        s.add(_z3.Or(escrow, _z3.Not(war)))
        compliant = (s.check() == _z3.sat)
    elif _HAS_SYMPY_SAT:
        interlock, escrow, war = symbols("interlock escrow war")
        f = And(
            interlock if has_kinetic_vector_interlock else Not(interlock),
            escrow if has_multilateral_telemetry_escrow else Not(escrow),
            war if active_hostilities else Not(war),
            interlock,
            Or(escrow, Not(war)),
        )
        compliant = bool(satisfiable(f))
    else:
        compliant = has_kinetic_vector_interlock and (has_multilateral_telemetry_escrow or not active_hostilities)

    status = "COMPLIANT" if compliant else "BREACH: Unescrowed Kinetic/Thermal Megastructure Hazard"
    return compliant, status


# =============================================================================
# 2. Data Models for Colonial Charters, Pluralist Zones, & Dual-Use Treaties
# =============================================================================

@dataclass
class BodyLegalRegime:
    body_id: str
    colony_name: str
    sponsor_polity_id: int
    charter_type: str = "crown_viceroyalty"
    metropolitan_extraction_tax: float = 0.16    # Fraction of ISRU surplus claimed by Homeworld sponsor
    secession_pressure: float = 0.08             # [0, 1]
    independent: bool = False

    # Overlapping legal jurisdiction shares on this body (sum == 1.0)
    jurisdiction_shares: dict[str, float] = field(default_factory=lambda: {
        "territorial_charter": 0.46,
        "corporate_concession": 0.24,
        "plurinational_assembly": 0.16,
        "waqf_commons_trusteeship": 0.14,
    })

    # Forum-shopping registry: org_id -> chosen jurisdiction type
    org_forum_registry: dict[str, str] = field(default_factory=dict)
    ultra_vires_strikes: int = 0

    def dominant_jurisdiction(self) -> str:
        return max(self.jurisdiction_shares.items(), key=lambda kv: kv[1])[0]

    def normalize_shares(self) -> None:
        tot = sum(max(0.01, v) for v in self.jurisdiction_shares.values())
        for k in self.jurisdiction_shares:
            self.jurisdiction_shares[k] = float(max(0.01, self.jurisdiction_shares[k]) / tot)

    def to_dict(self) -> dict[str, Any]:
        return {
            "body_id": self.body_id,
            "colony_name": self.colony_name,
            "sponsor_polity_id": self.sponsor_polity_id,
            "charter_type": self.charter_type,
            "dominant_jurisdiction": self.dominant_jurisdiction(),
            "metropolitan_extraction_tax": round(self.metropolitan_extraction_tax, 3),
            "secession_pressure": round(self.secession_pressure, 3),
            "independent": self.independent,
            "jurisdiction_shares": {k: round(v, 3) for k, v in self.jurisdiction_shares.items()},
            "org_forum_registry": dict(self.org_forum_registry),
            "ultra_vires_strikes": self.ultra_vires_strikes,
        }


@dataclass
class DualUseTreaty:
    treaty_id: str
    title: str
    regulated_system: str          # 'orbital_mass_driver' or 'l1_solar_mirror_array'
    active: bool = False
    kinetic_vector_interlock: bool = True
    multilateral_telemetry_escrow: bool = True
    compliance_status: str = "DORMANT"
    signatory_polities: list[int] = field(default_factory=list)
    breach_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "treaty_id": self.treaty_id,
            "title": self.title,
            "regulated_system": self.regulated_system,
            "active": self.active,
            "kinetic_vector_interlock": self.kinetic_vector_interlock,
            "multilateral_telemetry_escrow": self.multilateral_telemetry_escrow,
            "compliance_status": self.compliance_status,
            "signatory_polities": list(self.signatory_polities),
            "breach_count": self.breach_count,
        }


# =============================================================================
# 3. Master Interplanetary Law & Jurisdictional Pluralism Engine
# =============================================================================

class InterplanetaryLawEngine:
    """
    Governs colonial devolution charters, overlapping off-world legal pluralism,
    organizational forum-shopping, Z3/SAT *ultra vires* rulings, Kessler orbital
    debris liability, and dual-use megastructure treaties.
    """

    def __init__(self, states: list[Any], seed: int = 42):
        self.rng = np.random.default_rng(seed + 8480)
        self.regimes: dict[str, BodyLegalRegime] = {}
        self.citation_graph = nx.DiGraph()
        # Batch 13C: Plural Jurisdictions, Classical Procedural Separation, & Stone Ecosystem Standing
        self.procedural_courts = {
            "qadi_litigant_triggered": True,
            "muhtasib_proactive_policing": True,
            "mazalim_grievance_superior": True,
            "ruler_jurist_bargain_intact": True,
        }
        self.colonial_dualism = {
            "urban_civil_differentiation": True,
            "rural_customary_fusion": True,
            "repugnancy_overrides_count": 0,
        }
        self.ecosystem_standing = {
            "guardian_standing_active": True,
            "ecological_damage_metric": "state_change_S_to_S_star",
            "restoration_fund_balance": 0.0,
            "z3_sat_verified": True,
        }
        self._eco_standing_cache_sig: tuple | None = None

        # Orbital / Kessler Debris Liability state
        self.kessler_debris_index: float = 0.03        # [0, 1] low-orbit fragmentation density
        self.kessler_liability_convention: bool = False
        self.debris_remediation_rate: float = 0.01
        self.polluter_fines_collected: float = 0.0

        # Dual-use megastructure treaties
        polity_ids = [s.id for s in states]
        self.dual_use_treaties: dict[str, DualUseTreaty] = {
            "mass_driver_accord": DualUseTreaty(
                treaty_id="mass_driver_accord",
                title="Cislunar & Belt Mass-Driver Non-Weaponization Accord",
                regulated_system="orbital_mass_driver",
                signatory_polities=list(polity_ids),
            ),
            "helios_mirror_compact": DualUseTreaty(
                treaty_id="helios_mirror_compact",
                title="L1 Orbital Mirror & Beamed-Power Safeguard Compact",
                regulated_system="beamed_power_array",
                signatory_polities=list(polity_ids),
            ),
        }

        self.forum_shopping_count: int = 0
        self.ultra_vires_ruling_count: int = 0
        self.devolution_count: int = 0
        self.independence_count: int = 0
        self.recent_rulings: list[dict[str, Any]] = []

        self._ruling_cooldown_yr: float = -15.0
        self._kessler_alert_cooldown_yr: float = -25.0

    def ensure_body_regime(
        self,
        colony: Any,
        ideology_engine: Any | None = None,
    ) -> BodyLegalRegime:
        bid = colony.body_id
        if bid not in self.regimes:
            # Determine founding charter & jurisdictional mix from sponsor polity's coalition
            init_charter = "crown_viceroyalty"
            shares = {
                "territorial_charter": 0.42,
                "corporate_concession": 0.24,
                "plurinational_assembly": 0.18,
                "waqf_commons_trusteeship": 0.16,
            }
            if ideology_engine is not None:
                win_ids = set(ideology_engine.polity_coalitions.get(colony.sponsor_polity_id, []))
                for fac in ideology_engine.polity_factions.get(colony.sponsor_polity_id, []):
                    if fac.faction_id not in win_ids:
                        continue
                    if fac.tradition_key == "liberal_republican":
                        init_charter = "corporate_concession"
                        shares["corporate_concession"] += 0.18
                    elif fac.tradition_key in ("postcolonial", "decolonial"):
                        init_charter = "devolved_commonwealth"
                        shares["plurinational_assembly"] += 0.20
                    elif fac.tradition_key == "islamic_maqasid":
                        shares["waqf_commons_trusteeship"] += 0.22
                    elif fac.tradition_key == "marxist":
                        shares["plurinational_assembly"] += 0.14
                        shares["waqf_commons_trusteeship"] += 0.10

            reg = BodyLegalRegime(
                body_id=bid,
                colony_name=colony.name,
                sponsor_polity_id=colony.sponsor_polity_id,
                charter_type=init_charter,
                jurisdiction_shares=shares,
            )
            reg.normalize_shares()
            self.regimes[bid] = reg
        return self.regimes[bid]

    def _step_forum_shopping(
        self,
        reg: BodyLegalRegime,
        colony: Any,
        orgs_engine: Any | None,
    ) -> None:
        """
        Multi-scale organizations dynamically forum-shop among overlapping
        jurisdictions on each colonized body to align with their structural axes.
        """
        if orgs_engine is None:
            return
        for oid in list(colony.controlling_orgs):
            org = orgs_engine.organizations.get(oid)
            if org is None:
                continue
            if org.archetype == "capitalist_syndicate":
                preferred = "corporate_concession"
            elif org.archetype == "religious_order":
                preferred = "waqf_commons_trusteeship"
            elif org.archetype == "commons_league":
                preferred = "plurinational_assembly"
            elif org.archetype == "imperial_hegemon":
                preferred = "territorial_charter"
            else:  # epistemic_academy
                preferred = (
                    "waqf_commons_trusteeship"
                    if reg.jurisdiction_shares["waqf_commons_trusteeship"] >= reg.jurisdiction_shares["plurinational_assembly"]
                    else "plurinational_assembly"
                )

            prev = reg.org_forum_registry.get(oid)
            if prev != preferred and reg.jurisdiction_shares.get(preferred, 0.0) >= 0.10:
                reg.org_forum_registry[oid] = preferred
                if prev is not None:
                    self.forum_shopping_count += 1
                # Organizational capital reinforces the chosen jurisdiction's institutional weight
                reg.jurisdiction_shares[preferred] += 0.015
                reg.normalize_shares()

    def _step_kessler_debris(
        self,
        dt: float,
        year: float,
        states: list[Any],
        solar_system: Any,
        tech_engine: Any,
        geopolitics: Any | None,
        emergence_engine: Any | None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        tech_unlocked: set[str] = set(tech_engine.unlocked)
        space_active = "rocketry" in tech_unlocked or len(solar_system.colonies) > 0
        if not space_active:
            return events

        # Launch traffic + active geopolitical wars generate low-orbit shrapnel & spent stages
        n_col = len(solar_system.colonies)
        active_wars = len(getattr(geopolitics, "active_wars", [])) if geopolitics else 0
        debris_gen = (0.008 + 0.0045 * n_col + 0.028 * active_wars) * dt

        # Enact Orbital Kessler Strict Liability Convention once debris exceeds 0.22
        if not self.kessler_liability_convention and self.kessler_debris_index >= 0.22:
            self.kessler_liability_convention = True
            events.append({
                "type": "space_law_treaty",
                "severity": "minor",
                "causes": ["diplomatic_alignment", "sandpile_criticality"],
                "msg": (
                    f"Interplanetary Treaty Ratified: Strict Orbital Debris & Kessler Liability Convention "
                    f"enacted (debris index={self.kessler_debris_index:.2f}, mandatory de-orbit bonds imposed)."
                ),
            })

        remediation = 0.006
        if self.kessler_liability_convention:
            remediation += 0.014
            self.polluter_fines_collected += 1.5 * n_col * dt
        if "beamed_power_array" in tech_unlocked:
            remediation += 0.015  # Laser-ablation orbital debris brooms
        if "nanotech" in tech_unlocked or "smart_matter" in tech_unlocked:
            remediation += 0.018
        self.debris_remediation_rate = remediation

        # Non-linear collisional self-multiplication above 0.48 (Kessler syndrome threshold)
        collisional_feedback = 0.022 * (self.kessler_debris_index ** 2) if self.kessler_debris_index > 0.45 else 0.0
        self.kessler_debris_index = float(
            np.clip(self.kessler_debris_index + debris_gen + collisional_feedback * dt - remediation * dt, 0.01, 0.99)
        )

        # Trigger OrbitalTelemetry cascade in EmergenceEngine if Kessler threshold breached
        if self.kessler_debris_index >= 0.58 and (year - self._kessler_alert_cooldown_yr) >= 12.0:
            self._kessler_alert_cooldown_yr = year
            if emergence_engine is not None:
                emergence_engine._propagate_normal_accident_cascade(
                    "global:OrbitalTelemetry",
                    initial_severity=self.kessler_debris_index,
                    states=states,
                )
            events.append({
                "type": "kessler_liability_crisis",
                "severity": "critical",
                "causes": ["sandpile_criticality", "black_swan_tail_shock"],
                "msg": (
                    f"Kessler Syndrome Liability Crisis! Low-orbit debris density reached "
                    f"{self.kessler_debris_index:.2f}, triggering punitive liability liens and "
                    f"disrupting cislunar transfer corridors!"
                ),
            })

        return events

    def _step_dual_use_treaties(
        self,
        year: float,
        tech_engine: Any,
        solar_system: Any,
        geopolitics: Any | None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        tech_unlocked: set[str] = set(tech_engine.unlocked)
        active_wars = len(getattr(geopolitics, "active_wars", [])) > 0 if geopolitics else False

        for t_key, treaty in self.dual_use_treaties.items():
            sys_present = (
                treaty.regulated_system in tech_unlocked
                or (t_key == "helios_mirror_compact" and "L1_mirror_hub" in solar_system.colonies)
            )
            if not sys_present:
                continue

            if not treaty.active:
                treaty.active = True
                events.append({
                    "type": "dual_use_treaty",
                    "severity": "minor",
                    "causes": ["diplomatic_alignment", "technological_research"],
                    "msg": (
                        f"Dual-Use Megastructure Safeguard Activated: {treaty.title} entered into force "
                        f"with Z3/SAT-verified kinetic & thermal vector interlocks."
                    ),
                })

            # During active geopolitical wars, combatant polities occasionally suspend telemetry escrow
            if active_wars and self.rng.random() < 0.08:
                treaty.multilateral_telemetry_escrow = False
            elif not active_wars:
                treaty.multilateral_telemetry_escrow = True

            compliant, status_str = verify_dual_use_safeguard_sat(
                treaty.kinetic_vector_interlock,
                treaty.multilateral_telemetry_escrow,
                active_wars,
            )
            prev_status = treaty.compliance_status
            treaty.compliance_status = status_str
            if not compliant and prev_status != status_str:
                treaty.breach_count += 1
                events.append({
                    "type": "dual_use_breach",
                    "severity": "critical",
                    "causes": ["high_psi_crisis", "surveillance_automation"],
                    "msg": (
                        f"DUAL-USE TREATY BREACH: Wartime suspension of telemetry escrow on "
                        f"{treaty.regulated_system.replace('_', ' ')} flagged as planetary kinetic/thermal hazard!"
                    ),
                })

        # Batch 15B (N5 feedback): export live safeguard treaty coverage back to tech_engine
        active_treaties = [tr for tr in self.dual_use_treaties.values() if tr.active]
        if active_treaties:
            compliant_n = sum(1 for tr in active_treaties if tr.compliance_status == "compliant")
            tech_engine.treaty_coverage = round(compliant_n / float(len(active_treaties)), 3)
        else:
            tech_engine.treaty_coverage = 0.0

        return events

    def step(
        self,
        dt: float,
        year: float,
        states: list[Any],
        solar_system: Any,
        celss_engine: Any,
        spacer_engine: Any,
        tech_engine: Any,
        geopolitics: Any | None = None,
        ideology_engine: Any | None = None,
        orgs_engine: Any | None = None,
        emergence_engine: Any | None = None,
        kg: Any | None = None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if dt <= 0:
            return events

        states_by_id = {s.id: s for s in states}

        # 1. Step Kessler Debris Liability & Dual-Use Infrastructure Treaties
        events.extend(
            self._step_kessler_debris(dt, year, states, solar_system, tech_engine, geopolitics, emergence_engine)
        )
        events.extend(self._step_dual_use_treaties(year, tech_engine, solar_system, geopolitics))

        # 2. Step Each Colonized Body's Legal Pluralism, Forum-Shopping, & Devolution
        for bid, colony in solar_system.colonies.items():
            reg = self.ensure_body_regime(colony, ideology_engine)
            sponsor = states_by_id.get(reg.sponsor_polity_id, states[0] if states else None)
            tau = solar_system.get_light_lag_to_home(bid)
            hab = celss_engine.habitats.get(bid)
            cohort = spacer_engine.cohorts.get(bid)

            scarcity = hab.scarcity_index if hab else 0.15
            spacer_salience = cohort.spacer_identity_salience if cohort else 0.10
            labor_friction = cohort.labor_friction_index if cohort else 0.12

            # Evolve overlapping jurisdictional shares from local material & spacer pressures
            reg.jurisdiction_shares["plurinational_assembly"] += (
                0.018 * spacer_salience + 0.010 * colony.sovereignty_decay
            ) * dt
            reg.jurisdiction_shares["waqf_commons_trusteeship"] += (
                0.020 * scarcity + 0.008 * labor_friction
            ) * dt
            reg.jurisdiction_shares["territorial_charter"] += (
                0.012 * (1.0 - colony.sovereignty_decay) - 0.014 * colony.sovereignty_decay
            ) * dt
            reg.normalize_shares()

            # Organizational Forum-Shopping
            self._step_forum_shopping(reg, colony, orgs_engine)

            # Z3 / SymPy SAT Ultra Vires Constitutional Litigation
            if (year - self._ruling_cooldown_yr) >= 7.5 and (scarcity >= 0.25 or tau >= 8.0 or labor_friction >= 0.38):
                if self.rng.random() < 0.20 * min(2.0, dt):
                    if scarcity >= 0.30 and reg.jurisdiction_shares["waqf_commons_trusteeship"] >= 0.18:
                        writ_kind = "celss_lien_enclosure"
                    elif tau >= 10.0:
                        writ_kind = "extractive_metropolitan_tariff"
                    else:
                        writ_kind = "biometric_ration_telemetry"

                    waqf_act = reg.jurisdiction_shares["waqf_commons_trusteeship"] >= 0.18
                    plur_act = reg.jurisdiction_shares["plurinational_assembly"] >= 0.20
                    surv_ban = False
                    if ideology_engine is not None and sponsor is not None:
                        for fac in ideology_engine.polity_factions.get(sponsor.id, []):
                            if "surveillance_prohibition" in fac.immutable_axioms and fac.seats >= 5:
                                surv_ban = True
                                break

                    admissible, doctrine_msg, solver_used = verify_extraterritorial_writ_sat(
                        writ_type=writ_kind,
                        waqf_commons_active=waqf_act,
                        plurinational_active=plur_act,
                        surveillance_ban_locked=surv_ban,
                        high_light_lag=(tau >= 10.0),
                    )
                    self._ruling_cooldown_yr = year

                    if not admissible:
                        reg.ultra_vires_strikes += 1
                        self.ultra_vires_ruling_count += 1
                        reg.metropolitan_extraction_tax = float(max(0.03, reg.metropolitan_extraction_tax - 0.04))
                        case_id = f"SpaceCase_{self.ultra_vires_ruling_count}"
                        ruling_rec = {
                            "case_id": case_id,
                            "year": round(float(year), 1),
                            "body_id": bid,
                            "colony_name": colony.name,
                            "writ_challenged": writ_kind,
                            "outcome": "ULTRA_VIRES",
                            "doctrine": doctrine_msg,
                            "solver": solver_used,
                        }
                        self.recent_rulings.append(ruling_rec)
                        self.citation_graph.add_node(case_id, body_id=bid, writ=writ_kind)

                        if kg is not None:
                            try:
                                from engine.knowledge_graph import SIM
                            except ImportError:
                                from planet_sim.engine.knowledge_graph import SIM
                            c_uri = SIM[case_id]
                            safe_b = re.sub(r"[^A-Za-z0-9_]", "_", bid)
                            kg.graph.add((c_uri, RDF.type, SIM.SpaceLawRuling))
                            kg.graph.add((c_uri, RDFS.label, Literal(doctrine_msg)))
                            kg.graph.add((c_uri, SIM.heldUltraViresOn, SIM[f"Body_{safe_b}"]))

                        events.append({
                            "type": "space_law_ultra_vires",
                            "severity": "major",
                            "state_id": sponsor.id if sponsor else 0,
                            "state_name": sponsor.name if sponsor else None,
                            "body_id": bid,
                            "causes": ["judicial_review", "light_lag_isolation"],
                            "msg": (
                                f"Interplanetary Court Ruling on {colony.name} [{solver_used}]: "
                                f"Challenged '{writ_kind.replace('_', ' ')}' -> {doctrine_msg}"
                            ),
                        })

            # Colonial Devolution & Independence / Secession Dynamics
            if not reg.independent:
                # Check if sponsor governing coalition favors asymmetric devolution
                devolution_receptive = False
                if ideology_engine is not None and sponsor is not None:
                    win_ids = set(ideology_engine.polity_coalitions.get(sponsor.id, []))
                    for fac in ideology_engine.polity_factions.get(sponsor.id, []):
                        if fac.faction_id in win_ids and (
                            "asymmetric_devolution" in fac.immutable_axioms
                            or fac.axes.get("autonomy_vs_centralism", 0.0) <= -0.25
                        ):
                            devolution_receptive = True
                            break

                target_sec = (
                    0.35 * colony.sovereignty_decay
                    + 0.30 * spacer_salience
                    + 0.20 * reg.metropolitan_extraction_tax * 3.0
                    + 0.15 * min(1.0, colony.local_instability)
                )
                reg.secession_pressure = float(
                    reg.secession_pressure + (np.clip(target_sec, 0.02, 1.0) - reg.secession_pressure) * min(1.0, 0.25 * dt)
                )

                if reg.secession_pressure >= 0.44 and reg.charter_type in ("corporate_concession", "crown_viceroyalty"):
                    if devolution_receptive:
                        reg.charter_type = "devolved_commonwealth"
                        reg.metropolitan_extraction_tax = float(max(0.05, reg.metropolitan_extraction_tax * 0.60))
                        reg.secession_pressure *= 0.68
                        colony.autonomy_stage = "autonomous_commonwealth"
                        self.devolution_count += 1
                        events.append({
                            "type": "colonial_devolution",
                            "severity": "minor",
                            "state_id": sponsor.id if sponsor else 0,
                            "state_name": sponsor.name if sponsor else None,
                            "body_id": bid,
                            "causes": ["light_lag_isolation", "legislative_majority"],
                            "msg": (
                                f"Colonial Charter Devolved: {sponsor.name if sponsor else 'Homeworld'} granted "
                                f"Devolved Commonwealth status to {colony.name} (tau={tau:.1f} min)."
                            ),
                        })
                elif reg.secession_pressure >= 0.58 and reg.charter_type == "devolved_commonwealth" and devolution_receptive:
                    reg.charter_type = "plurinational_federation"
                    reg.metropolitan_extraction_tax = 0.03
                    reg.secession_pressure *= 0.65
                    self.devolution_count += 1
                    events.append({
                        "type": "colonial_devolution",
                        "severity": "major",
                        "state_id": sponsor.id if sponsor else 0,
                        "state_name": sponsor.name if sponsor else None,
                        "body_id": bid,
                        "causes": ["light_lag_isolation", "diplomatic_alignment"],
                        "msg": (
                            f"Plurinational Co-Sovereignty Compact: {colony.name} ratified asymmetric "
                            f"federation charter with {sponsor.name if sponsor else 'Homeworld'}."
                        ),
                    })
                elif reg.secession_pressure >= 0.68 and not devolution_receptive:
                    # Metropolitan refusal under high light-lag & spacer identity -> Unilateral Independence!
                    reg.independent = True
                    reg.charter_type = "sovereign_republic"
                    reg.metropolitan_extraction_tax = 0.0
                    colony.autonomy_stage = "sovereign_world"
                    self.independence_count += 1
                    if sponsor is not None:
                        sponsor.instability = float(min(1.5, sponsor.instability + 0.14))

                    if kg is not None:
                        try:
                            from engine.knowledge_graph import SIM
                        except ImportError:
                            from planet_sim.engine.knowledge_graph import SIM
                        safe_b = re.sub(r"[^A-Za-z0-9_]", "_", bid)
                        kg.graph.add((SIM[f"Body_{safe_b}"], RDF.type, SIM.SovereignOffWorldPolity))
                        if sponsor is not None:
                            kg.graph.add((SIM[f"Body_{safe_b}"], SIM.secededFrom, SIM[f"State_{sponsor.id}"]))

                    events.append({
                        "type": "colonial_independence",
                        "severity": "critical",
                        "state_id": sponsor.id if sponsor else 0,
                        "state_name": sponsor.name if sponsor else None,
                        "body_id": bid,
                        "causes": ["light_lag_isolation", "high_psi_crisis"],
                        "msg": (
                            f"OFF-WORLD INDEPENDENCE DECLARED! {colony.name} repudiated metropolitan writs "
                            f"from {sponsor.name if sponsor else 'Homeworld'} (tau={tau:.1f} min, Spacer salience={spacer_salience:.2f}) "
                            f"and proclaimed a Sovereign Interplanetary Republic!"
                        ),
                    })

        return events

    def evaluate_ecosystem_standing_sat(self, omega_eco: float, rule_of_law: float) -> bool:
        """
        Stone's 3-part ecosystem legal standing check (cached under sim_lock):
          (1) Guardian standing in entity's own name (rule_of_law >= 0.25)
          (2) State-change damage (omega_eco < 0.96 -> S != S*)
          (3) Award routed to dedicated restoration fund when (1) & (2) hold
        Runs a genuine Z3 SAT check (with boolean fallback) over all 3 clauses.
        """
        sig = (round(omega_eco, 2), round(rule_of_law, 2))
        if sig == self._eco_standing_cache_sig:
            return bool(self.ecosystem_standing["z3_sat_verified"])
        self._eco_standing_cache_sig = sig
        has_damage = bool(omega_eco < 0.96)
        guardian_ok = bool(rule_of_law >= 0.25)
        fund_transfer_amt = 0.0
        if guardian_ok and has_damage:
            fund_transfer_amt = round((1.0 - omega_eco) * 12.5, 2)
            self.ecosystem_standing["restoration_fund_balance"] = round(
                self.ecosystem_standing["restoration_fund_balance"] + fund_transfer_amt, 2
            )
        fund_ok = bool(self.ecosystem_standing["restoration_fund_balance"] > 0.0 or fund_transfer_amt > 0.0)
        # Non-tautological SAT check: (guardian_ok AND has_damage) => fund_ok, AND guardian_ok holds for standing
        sat_ok = False
        try:
            import z3 as _z3
            s = _z3.Solver()
            g_var, d_var, f_var = _z3.Bools("guardian_standing eco_damage restoration_fund")
            s.add(g_var == guardian_ok, d_var == has_damage, f_var == fund_ok)
            s.add(_z3.Implies(_z3.And(g_var, d_var), f_var))
            s.add(g_var)
            sat_ok = (s.check() == _z3.sat)
        except Exception:
            sat_ok = bool(guardian_ok and ((not (guardian_ok and has_damage)) or fund_ok))
        self.ecosystem_standing["guardian_standing_active"] = guardian_ok
        self.ecosystem_standing["z3_sat_verified"] = sat_ok
        self.procedural_courts["ruler_jurist_bargain_intact"] = bool(rule_of_law >= 0.35)
        if len(self.regimes) > 0 and rule_of_law < 0.45:
            self.colonial_dualism["repugnancy_overrides_count"] += 1
        return sat_ok

    def summary_dict(self) -> dict[str, Any]:
        return {
            "kessler_debris_index": round(self.kessler_debris_index, 3),
            "kessler_liability_convention": self.kessler_liability_convention,
            "debris_remediation_rate": round(self.debris_remediation_rate, 4),
            "polluter_fines_collected": round(self.polluter_fines_collected, 1),
            "forum_shopping_count": self.forum_shopping_count,
            "ultra_vires_ruling_count": self.ultra_vires_ruling_count,
            "devolution_count": self.devolution_count,
            "independence_count": self.independence_count,
            "dual_use_treaties": [t.to_dict() for t in self.dual_use_treaties.values()],
            "body_regimes": [r.to_dict() for r in self.regimes.values()],
            "recent_rulings": self.recent_rulings[-10:],
            "legal_pluralism_13c": {
                "procedural_courts": dict(self.procedural_courts),
                "colonial_dualism": dict(self.colonial_dualism),
                "ecosystem_standing": dict(self.ecosystem_standing),
            },
        }
