"""
planet_sim/celss_thermodynamics.py
Closed-Ecological Life-Support Systems (CELSS), Strict Mass/Energy Conservation,
Exergy & EROI Budgets, and Robotic ISRU Volatile/Propellant Depots
(100% Torch-Free, Zero-LLM).

Implements:
  1. Strict compartment mass conservation per off-world habitat:
       O2 + CO2_waste, Potable_H2O + Brine_waste, Buffer_N2, Biomass + Organic_waste
     satisfying:
       M_total(t + dt) == M_total(t) + M_isru_in + M_resupply_in - M_leak_vented
     with explicit floating-point mass-balance residual tracking.
  2. Exergy & EROI (Energy Return on Investment) budgets combining 1/r^2 solar
     insolation, L1 beamed microwave power, geothermal/tidal flux, fission, and
     D-He3 fusion, triaged across survival life-support, shielding/maintenance,
     and ISRU industrial expansion.
  3. Robotic ISRU volatile & propellant depots (water-ice electrolysis to LH2/LOX
     and siderophile/PGM refining), supplying habitat make-up volatiles and
     discounting orbital Delta-v in `solar_system_engine.py`.
  4. Direct feedback into `emergence_engine.py` (tight-coupling HydroCELSS /
     EnergyGrid cascades & polity instability psi) and `ideology_dynamics.py`
     (celss_scarcity material pressure driving commons & precaution shifts).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    from engine.repo_loader import init_refinement_repos
except ImportError:
    from planet_sim.engine.repo_loader import init_refinement_repos

init_refinement_repos()


# Per-capita annual metabolic baselines (kg / person / year)
O2_KG_PER_CAP_YR: float = 306.6          # ~0.84 kg O2/day -> stoichiometrically yields ~1.00 kg CO2/day (tracked in O2-eq mass)
H2O_KG_PER_CAP_YR: float = 1_460.0       # ~4.00 kg/day potable + hygiene loop turnover
BIOMASS_KG_PER_CAP_YR: float = 226.3     # ~0.62 kg dry food/day (~2,550 kcal/day)
N2_BUFFER_KG_PER_CAP: float = 420.0      # Pressurized habitat N2 buffer inventory per resident
LIFESUPPORT_MW_PER_1K_POP: float = 2.85  # Bioregenerative lighting, Sabatier, electrolysis, thermal control


@dataclass
class RoboticISRUDepot:
    body_id: str
    harvester_units: int = 4
    water_ice_tons: float = 120.0
    propellant_lh2_lox_tons: float = 65.0
    refined_metals_tons: float = 80.0
    annual_volatile_yield_tons: float = 0.0
    annual_propellant_yield_tons: float = 0.0
    annual_metal_yield_tons: float = 0.0
    dv_discount_factor: float = 0.05     # [0, 0.42] orbital refuel discount exported to SolarSystemEngine

    def to_dict(self) -> dict[str, Any]:
        return {
            "body_id": self.body_id,
            "harvester_units": self.harvester_units,
            "water_ice_tons": round(self.water_ice_tons, 1),
            "propellant_lh2_lox_tons": round(self.propellant_lh2_lox_tons, 1),
            "refined_metals_tons": round(self.refined_metals_tons, 1),
            "annual_volatile_yield_tons": round(self.annual_volatile_yield_tons, 1),
            "annual_propellant_yield_tons": round(self.annual_propellant_yield_tons, 1),
            "annual_metal_yield_tons": round(self.annual_metal_yield_tons, 1),
            "dv_discount_factor": round(self.dv_discount_factor, 3),
        }


@dataclass
class HabitatCELSSState:
    body_id: str
    population_supported: float

    # Active breathable / potable / edible stocks (kg)
    o2_kg: float
    h2o_kg: float
    buffer_n2_kg: float
    biomass_kg: float

    # Unprocessed closed-loop waste pools awaiting bioregeneration (kg)
    co2_o2eq_waste_kg: float = 0.0
    brine_greywater_kg: float = 0.0
    organic_waste_kg: float = 0.0

    # Loop performance & shielding
    loop_closure_efficiency: float = 0.78    # [0.55, 0.994]
    seal_leakage_rate_yr: float = 0.018      # Fractional atmospheric loss per year
    radiation_shielding: float = 0.62        # [0.15, 0.99] regolith/water/magnetic shielding
    effective_radiation_dose: float = 0.15   # [0.0, 1.0] residual hazard

    # Exergy & EROI telemetry
    gross_power_mw: float = 12.0
    eroi: float = 6.5
    lifesupport_power_mw: float = 6.0
    maintenance_power_mw: float = 3.0
    isru_power_mw: float = 3.0
    power_sufficiency: float = 1.0           # [0.0, 1.5]

    # Strict mass-conservation audit ledger (kg)
    cumulative_isru_input_kg: float = 0.0
    cumulative_import_input_kg: float = 0.0
    cumulative_vented_loss_kg: float = 0.0
    mass_conservation_error_kg: float = 0.0

    # Composite scarcity / bottleneck index in [0, 1]
    scarcity_index: float = 0.10
    limiting_bottleneck: str = "nominal"

    @property
    def total_compartment_mass_kg(self) -> float:
        return float(
            self.o2_kg
            + self.co2_o2eq_waste_kg
            + self.h2o_kg
            + self.brine_greywater_kg
            + self.buffer_n2_kg
            + self.biomass_kg
            + self.organic_waste_kg
        )

    def reserve_years_o2(self) -> float:
        denom = max(1.0, self.population_supported * O2_KG_PER_CAP_YR * (1.0 - self.loop_closure_efficiency + 0.05))
        return float(self.o2_kg / denom)

    def reserve_years_h2o(self) -> float:
        denom = max(1.0, self.population_supported * H2O_KG_PER_CAP_YR * (1.0 - self.loop_closure_efficiency + 0.05))
        return float(self.h2o_kg / denom)

    def to_dict(self) -> dict[str, Any]:
        return {
            "body_id": self.body_id,
            "population_supported": round(self.population_supported, 0),
            "o2_tons": round(self.o2_kg / 1000.0, 2),
            "h2o_tons": round(self.h2o_kg / 1000.0, 2),
            "buffer_n2_tons": round(self.buffer_n2_kg / 1000.0, 2),
            "biomass_tons": round(self.biomass_kg / 1000.0, 2),
            "waste_pool_tons": round(
                (self.co2_o2eq_waste_kg + self.brine_greywater_kg + self.organic_waste_kg) / 1000.0, 2
            ),
            "total_compartment_mass_tons": round(self.total_compartment_mass_kg / 1000.0, 3),
            "mass_conservation_error_kg": round(self.mass_conservation_error_kg, 6),
            "loop_closure_efficiency": round(self.loop_closure_efficiency, 4),
            "radiation_shielding": round(self.radiation_shielding, 3),
            "effective_radiation_dose": round(self.effective_radiation_dose, 3),
            "gross_power_mw": round(self.gross_power_mw, 2),
            "eroi": round(self.eroi, 2),
            "power_sufficiency": round(self.power_sufficiency, 3),
            "scarcity_index": round(self.scarcity_index, 3),
            "limiting_bottleneck": self.limiting_bottleneck,
            "o2_reserve_yrs": round(self.reserve_years_o2(), 2),
            "h2o_reserve_yrs": round(self.reserve_years_h2o(), 2),
        }


class CELSSThermodynamicsEngine:
    """
    Manages strict mass/energy conservation across all off-world CELSS habitats,
    computes heliocentric EROI & exergy allocations, operates robotic ISRU
    propellant/volatile depots, and couples life-support bottlenecks to
    `emergence_engine.py` and `ideology_dynamics.py`.
    """

    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed + 5150)
        self.habitats: dict[str, HabitatCELSSState] = {}
        self.depots: dict[str, RoboticISRUDepot] = {}
        self.scarcity_by_body: dict[str, float] = {}
        self.scarcity_by_state: dict[int, float] = {}
        self._crisis_cooldown_yr: dict[str, float] = {}

    def ensure_colony_habitat(self, colony: Any, body: Any) -> HabitatCELSSState:
        """Initializes mass-balanced CELSS & ISRU depot compartments for a new colony."""
        bid = colony.body_id
        if bid not in self.depots:
            init_units = 6 if body.body_class in ("asteroid_belt", "moon") else 4
            self.depots[bid] = RoboticISRUDepot(
                body_id=bid,
                harvester_units=init_units,
                water_ice_tons=180.0 * (0.4 + body.volatile_richness),
                propellant_lh2_lox_tons=75.0 * (0.3 + body.volatile_richness),
                refined_metals_tons=95.0 * (0.3 + body.metal_richness),
            )

        if bid not in self.habitats:
            pop = max(100.0, float(colony.population))
            # Seed initial 2.2-year breathable/potable inventory brought by founding flotilla
            hab = HabitatCELSSState(
                body_id=bid,
                population_supported=pop,
                o2_kg=pop * O2_KG_PER_CAP_YR * 1.35,
                h2o_kg=pop * H2O_KG_PER_CAP_YR * 1.40,
                buffer_n2_kg=pop * N2_BUFFER_KG_PER_CAP,
                biomass_kg=pop * BIOMASS_KG_PER_CAP_YR * 1.30,
                radiation_shielding=float(np.clip(0.55 + 0.25 * colony.infrastructure_level, 0.30, 0.96)),
            )
            self.habitats[bid] = hab
        return self.habitats[bid]

    def inject_external_volatiles(self, n2_kg_per_hab: float, h2o_kg_per_hab: float) -> None:
        """Routes externally synthesized N2/H2O (e.g. ammonia oxidation in space_economy) through the conservation ledger."""
        if not self.habitats or (n2_kg_per_hab <= 0.0 and h2o_kg_per_hab <= 0.0):
            return
        for hab in self.habitats.values():
            max_n2_add = max(0.0, hab.population_supported * 560.0 - hab.buffer_n2_kg)
            actual_n2 = min(n2_kg_per_hab, max_n2_add)
            actual_h2o = min(h2o_kg_per_hab, hab.population_supported * 400.0)
            hab.buffer_n2_kg += actual_n2
            hab.h2o_kg += actual_h2o
            hab.cumulative_import_input_kg += (actual_n2 + actual_h2o)

    def get_isru_dv_discounts(self) -> dict[str, float]:
        """Returns orbital propellant Delta-v discounts per off-world body in [0, 0.42]."""
        return {bid: dep.dv_discount_factor for bid, dep in self.depots.items()}

    def _compute_eroi_and_power(
        self,
        colony: Any,
        body: Any,
        tech_unlocked: set[str],
        l1_mirror_active: bool,
        unlocked_mechanisms: set[str],
    ) -> tuple[float, float]:
        """
        Computes (gross_power_mw, eroi) from local solar flux (1/r^2), beamed
        power, geothermal/tidal energy, fission, and D-He3 fusion.
        """
        pop_k = max(0.15, float(colony.population) / 1000.0)
        infra_scale = 0.65 + 1.85 * float(colony.infrastructure_level)

        # 1. Solar PV + L1 Beamed Microwave Power
        beamed_bonus = 0.65 if (l1_mirror_active and ("beamed_power_array" in tech_unlocked or "orbital_mirrors" in tech_unlocked)) else 0.0
        eff_solar_flux = min(4.2, float(body.solar_flux_rel) + beamed_bonus)
        pv_eff = 1.35 if "solar_grid" in tech_unlocked else 1.0
        solar_mw = pop_k * 2.4 * eff_solar_flux * pv_eff * infra_scale

        # 2. Endogenous Geothermal / Subsurface-Tidal + Fission
        fission_unlocked = "nuclear" in tech_unlocked or "fission" in tech_unlocked or "nuclear_thermal_drive" in tech_unlocked
        fission_mw = pop_k * (3.2 if fission_unlocked else 0.7) * infra_scale
        geotidal_mw = pop_k * 2.6 * float(body.geothermal_tidal_kw) * (1.3 if "electricity" in tech_unlocked else 0.8)

        # 3. D-He3 / Fusion Torch Reactors
        fusion_unlocked = "fusion" in tech_unlocked or "fusion_torch_drive" in tech_unlocked
        fusion_mw = pop_k * (7.5 * (0.5 + 0.5 * body.volatile_richness) if fusion_unlocked else 0.0) * infra_scale

        gross_mw = float(max(0.8, solar_mw + fission_mw + geotidal_mw + fusion_mw))

        # EROI calculation: penalized by harsh radiation/thermal maintenance overhead
        env_drag = 1.0 + 0.75 * float(body.radiation_load) + (0.45 if body.solar_flux_rel < 0.12 and not fusion_unlocked else 0.0)
        base_eroi = 4.2 + 2.2 * min(2.5, eff_solar_flux) + (4.5 if fission_unlocked else 0.0) + (9.5 if fusion_unlocked else 0.0)
        if "thermodynamic_accounting" in unlocked_mechanisms:
            base_eroi *= 1.16
        eroi = float(np.clip(base_eroi / env_drag, 1.4, 32.0))
        return gross_mw, eroi

    def step(
        self,
        dt: float,
        year: float,
        states: list[Any],
        solar_system: Any,
        atmosphere: Any,
        tech_engine: Any,
        orgs_engine: Any | None = None,
        emergence_engine: Any | None = None,
        kg: Any | None = None,
    ) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        if dt <= 0:
            return events

        tech_unlocked: set[str] = set(tech_engine.unlocked)
        unlocked_mechs: set[str] = set(orgs_engine.unlocked_mechanisms) if orgs_engine else set()
        l1_active = "L1_mirror_hub" in solar_system.colonies
        states_by_id = {s.id: s for s in states}

        # Baseline terrestrial scarcity for polities without off-world exposure
        if hasattr(atmosphere, "home_scarcity_score"):
            home_scarcity = float(atmosphere.home_scarcity_score())
        else:
            o2_def_home = max(0.0, (0.209 - float(atmosphere.oxygen)) / 0.209)
            h2o_def_home = max(0.0, (0.50 - float(atmosphere.water_liquid)) / 0.50)
            home_scarcity = float(
                np.clip(0.50 * (1.0 - float(atmosphere.habitability)) + 0.25 * o2_def_home + 0.25 * h2o_def_home, 0.0, 1.0)
            )
        self.scarcity_by_body["homeworld"] = round(home_scarcity, 4)

        polity_offworld_scarcities: dict[int, list[float]] = {s.id: [] for s in states}

        for bid, colony in solar_system.colonies.items():
            body = solar_system.bodies[bid]
            hab = self.ensure_colony_habitat(colony, body)
            depot = self.depots[bid]
            hab.population_supported = max(50.0, float(colony.population))
            pop = hab.population_supported

            # ------------------------------------------------------------------
            # 1. Update Technology-Driven Loop Closure, Leakage, & Shielding
            # ------------------------------------------------------------------
            target_closure = 0.76
            if "agriculture" in tech_unlocked and "genetics" in tech_unlocked:
                target_closure += 0.05
            if "closed_loop_celss" in tech_unlocked:
                target_closure += 0.09
            if "biotech" in tech_unlocked or "eco_eng" in tech_unlocked:
                target_closure += 0.05
            if "nanotech" in tech_unlocked or "smart_matter" in tech_unlocked:
                target_closure += 0.028
            if "waqf_celss_endowments" in unlocked_mechs or "bioregional_commons_veto" in unlocked_mechs:
                target_closure += 0.015
            hab.loop_closure_efficiency = float(np.clip(target_closure, 0.65, 0.994))

            base_leak = 0.020 * (1.15 - 0.5 * colony.infrastructure_level)
            if "nanotech" in tech_unlocked or "smart_matter" in tech_unlocked:
                base_leak *= 0.45
            hab.seal_leakage_rate_yr = float(np.clip(base_leak, 0.002, 0.045))

            shield_bonus = 0.14 if ("mag_shield" in tech_unlocked or "smart_matter" in tech_unlocked) else 0.0
            hab.radiation_shielding = float(
                np.clip(0.50 + 0.36 * colony.infrastructure_level + shield_bonus, 0.25, 0.99)
            )
            hab.effective_radiation_dose = float(
                np.clip(body.radiation_load * (1.0 - hab.radiation_shielding), 0.0, 1.0)
            )

            # ------------------------------------------------------------------
            # 2. Exergy & EROI Allocation (Life-Support Priority Triage)
            # ------------------------------------------------------------------
            gross_mw, eroi = self._compute_eroi_and_power(
                colony, body, tech_unlocked, l1_active, unlocked_mechs
            )
            hab.gross_power_mw = gross_mw
            hab.eroi = eroi
            net_deliverable_mw = gross_mw * (1.0 - 1.0 / max(1.15, eroi))

            req_lifesupport_mw = (pop / 1000.0) * LIFESUPPORT_MW_PER_1K_POP
            req_maint_mw = (pop / 1000.0) * (1.1 + 1.4 * body.radiation_load)

            hab.lifesupport_power_mw = min(net_deliverable_mw, req_lifesupport_mw)
            rem_mw = max(0.0, net_deliverable_mw - hab.lifesupport_power_mw)
            hab.maintenance_power_mw = min(rem_mw, req_maint_mw)
            hab.isru_power_mw = max(0.0, rem_mw - hab.maintenance_power_mw)

            lifesupport_throttle = float(
                np.clip(hab.lifesupport_power_mw / max(1e-4, req_lifesupport_mw), 0.15, 1.0)
            )
            hab.power_sufficiency = float(
                np.clip(net_deliverable_mw / max(1e-4, req_lifesupport_mw + req_maint_mw), 0.05, 1.5)
            )

            # ------------------------------------------------------------------
            # 3. Robotic ISRU Extraction & Propellant Refining
            # ------------------------------------------------------------------
            isru_tech_mult = 1.0 + (0.65 if "robotic_isru" in tech_unlocked else 0.0) + (0.45 if "ai" in tech_unlocked else 0.0)
            target_units = int(4 + round(colony.infrastructure_level * 18 * isru_tech_mult))
            if depot.harvester_units < target_units and depot.refined_metals_tons > 12.0:
                added = min(2, target_units - depot.harvester_units)
                depot.harvester_units += added
                depot.refined_metals_tons = max(0.0, depot.refined_metals_tons - 4.5 * added)

            power_factor = float(np.clip(0.35 + 0.65 * (hab.isru_power_mw / max(0.5, pop / 1000.0 * 1.5)), 0.20, 2.4))
            vol_harvest_tons = (
                depot.harvester_units * 14.5 * (0.12 + body.volatile_richness) * isru_tech_mult * power_factor * dt
            )
            metal_harvest_tons = (
                depot.harvester_units * 11.0 * (0.15 + body.metal_richness) * isru_tech_mult * power_factor * dt
            )

            # Allocate 58% of volatile ice to habitat water/O2 reserve, 42% to LH2/LOX propellant electrolysis
            ice_to_depot = 0.58 * vol_harvest_tons
            prop_to_depot = 0.42 * vol_harvest_tons
            depot.water_ice_tons += ice_to_depot
            depot.propellant_lh2_lox_tons += prop_to_depot
            depot.refined_metals_tons += metal_harvest_tons

            depot.annual_volatile_yield_tons = ice_to_depot / dt
            depot.annual_propellant_yield_tons = prop_to_depot / dt
            depot.annual_metal_yield_tons = metal_harvest_tons / dt

            # Low-gravity propellant depot discount (lower escape_dv_kms => stronger refueling leverage)
            well_advantage = float(np.clip(1.0 - body.escape_dv_kms / 9.5, 0.15, 0.96))
            stock_readiness = float(np.clip(depot.propellant_lh2_lox_tons / 450.0, 0.0, 1.0))
            depot.dv_discount_factor = float(0.42 * well_advantage * stock_readiness)

            # ------------------------------------------------------------------
            # 4. Strict Mass-Conserving CELSS Step (Exact Ledger Audit)
            # ------------------------------------------------------------------
            m_before = hab.total_compartment_mass_kg
            isru_in_kg = 0.0
            import_in_kg = 0.0
            vented_out_kg = 0.0

            # (a) Human metabolic transformation: active stocks -> waste pools (0 net mass change)
            o2_demand = pop * O2_KG_PER_CAP_YR * dt
            o2_consumed = min(hab.o2_kg, o2_demand)
            hab.o2_kg -= o2_consumed
            hab.co2_o2eq_waste_kg += o2_consumed

            h2o_demand = pop * H2O_KG_PER_CAP_YR * dt
            h2o_used = min(hab.h2o_kg, h2o_demand)
            hab.h2o_kg -= h2o_used
            hab.brine_greywater_kg += h2o_used

            bio_demand = pop * BIOMASS_KG_PER_CAP_YR * dt
            bio_eaten = min(hab.biomass_kg, bio_demand)
            hab.biomass_kg -= bio_eaten
            hab.organic_waste_kg += bio_eaten

            # (b) Bioregenerative & Sabatier loop recovery: waste pools -> active stocks (0 net mass change)
            rad_crop_penalty = 1.0 - 0.35 * hab.effective_radiation_dose
            eff_eta = hab.loop_closure_efficiency * lifesupport_throttle

            o2_recycled = min(hab.co2_o2eq_waste_kg, hab.co2_o2eq_waste_kg * eff_eta * min(1.0, 1.35 * dt))
            hab.co2_o2eq_waste_kg -= o2_recycled
            hab.o2_kg += o2_recycled

            h2o_recycled = min(hab.brine_greywater_kg, hab.brine_greywater_kg * eff_eta * min(1.0, 1.45 * dt))
            hab.brine_greywater_kg -= h2o_recycled
            hab.h2o_kg += h2o_recycled

            bio_recycled = min(
                hab.organic_waste_kg,
                hab.organic_waste_kg * eff_eta * rad_crop_penalty * min(1.0, 1.25 * dt),
            )
            hab.organic_waste_kg -= bio_recycled
            hab.biomass_kg += bio_recycled

            # (c) Irreversible airlock/seal leakage & brine purge -> vented_out_kg
            leak_frac = min(0.15, hab.seal_leakage_rate_yr * dt)
            o2_leak = hab.o2_kg * leak_frac
            n2_leak = hab.buffer_n2_kg * leak_frac
            brine_purge = hab.brine_greywater_kg * min(0.25, (1.0 - hab.loop_closure_efficiency) * 0.40 * dt)
            slag_purge = hab.organic_waste_kg * min(0.20, (1.0 - hab.loop_closure_efficiency) * 0.30 * dt)

            hab.o2_kg -= o2_leak
            hab.buffer_n2_kg -= n2_leak
            hab.brine_greywater_kg -= brine_purge
            hab.organic_waste_kg -= slag_purge
            vented_out_kg += (o2_leak + n2_leak + brine_purge + slag_purge)

            # (d) ISRU volatile replenishment & emergency Homeworld resupply -> isru_in_kg + import_in_kg
            target_o2 = pop * O2_KG_PER_CAP_YR * 1.15
            target_h2o = pop * H2O_KG_PER_CAP_YR * 1.20
            target_bio = pop * BIOMASS_KG_PER_CAP_YR * 1.10
            target_n2 = pop * N2_BUFFER_KG_PER_CAP

            need_o2_kg = max(0.0, target_o2 - hab.o2_kg)
            need_h2o_kg = max(0.0, target_h2o - hab.h2o_kg)
            need_bio_kg = max(0.0, target_bio - hab.biomass_kg)
            need_n2_kg = max(0.0, target_n2 - hab.buffer_n2_kg)

            # Draw from local ISRU water_ice_tons first (electrolysis + hydration + hydroponic feedstock)
            total_isru_req_tons = (need_o2_kg + need_h2o_kg + 0.70 * need_bio_kg + 0.25 * need_n2_kg) / 1000.0
            avail_isru_tons = min(depot.water_ice_tons * 0.65, total_isru_req_tons)
            if total_isru_req_tons > 1e-6 and avail_isru_tons > 0.0:
                fill_ratio = avail_isru_tons / total_isru_req_tons
                depot.water_ice_tons -= avail_isru_tons
                add_o2 = need_o2_kg * fill_ratio
                add_h2o = need_h2o_kg * fill_ratio
                add_bio = 0.70 * need_bio_kg * fill_ratio
                add_n2 = 0.25 * need_n2_kg * fill_ratio
                hab.o2_kg += add_o2
                hab.h2o_kg += add_h2o
                hab.biomass_kg += add_bio
                hab.buffer_n2_kg += add_n2
                isru_in_kg += (add_o2 + add_h2o + add_bio + add_n2)

            # Remaining gap partially covered by interplanetary logistics (penalized by transit time & Delta-v!)
            tw = solar_system.homeworld_transfers.get(bid)
            logistics_ease = 0.45 if tw is None else float(
                np.clip(1.0 / (1.0 + 0.14 * tw.effective_dv_kms + 0.85 * tw.transit_years), 0.06, 0.85)
            )
            rem_o2 = max(0.0, target_o2 * 0.85 - hab.o2_kg) * logistics_ease * min(1.0, dt)
            rem_h2o = max(0.0, target_h2o * 0.85 - hab.h2o_kg) * logistics_ease * min(1.0, dt)
            rem_bio = max(0.0, target_bio * 0.85 - hab.biomass_kg) * logistics_ease * min(1.0, dt)
            rem_n2 = max(0.0, target_n2 * 0.90 - hab.buffer_n2_kg) * logistics_ease * min(1.0, dt)

            hab.o2_kg += rem_o2
            hab.h2o_kg += rem_h2o
            hab.biomass_kg += rem_bio
            hab.buffer_n2_kg += rem_n2
            import_in_kg += (rem_o2 + rem_h2o + rem_bio + rem_n2)

            # Verify exact compartment mass conservation: m_after == m_before + in - out
            m_after = hab.total_compartment_mass_kg
            expected_m_after = m_before + isru_in_kg + import_in_kg - vented_out_kg
            hab.mass_conservation_error_kg = float(abs(m_after - expected_m_after))
            hab.cumulative_isru_input_kg += isru_in_kg
            hab.cumulative_import_input_kg += import_in_kg
            hab.cumulative_vented_loss_kg += vented_out_kg

            # ------------------------------------------------------------------
            # 5. Bottleneck & Scarcity Evaluation + Batch 1 Cascade Coupling
            # ------------------------------------------------------------------
            o2_suff = float(np.clip(hab.o2_kg / max(1.0, pop * O2_KG_PER_CAP_YR * 0.85), 0.0, 1.0))
            h2o_suff = float(np.clip(hab.h2o_kg / max(1.0, pop * H2O_KG_PER_CAP_YR * 0.85), 0.0, 1.0))
            bio_suff = float(np.clip(hab.biomass_kg / max(1.0, pop * BIOMASS_KG_PER_CAP_YR * 0.85), 0.0, 1.0))
            pwr_suff = float(np.clip(hab.power_sufficiency, 0.0, 1.0))
            rad_safety = 1.0 - hab.effective_radiation_dose

            bottlenecks = {
                "o2_reserve": 1.0 - o2_suff,
                "water_loop": 1.0 - h2o_suff,
                "caloric_biomass": 1.0 - bio_suff,
                "exergy_eroi": 1.0 - pwr_suff,
                "radiation_shielding": 1.0 - rad_safety,
            }
            worst_key, worst_val = max(bottlenecks.items(), key=lambda kv: kv[1])
            hab.limiting_bottleneck = worst_key if worst_val >= 0.12 else "nominal"
            hab.scarcity_index = float(
                np.clip(0.55 * worst_val + 0.45 * float(np.mean(list(bottlenecks.values()))), 0.0, 1.0)
            )
            self.scarcity_by_body[bid] = round(hab.scarcity_index, 4)

            if colony.sponsor_polity_id in polity_offworld_scarcities:
                polity_offworld_scarcities[colony.sponsor_polity_id].append(hab.scarcity_index)

            # Couple life-support scarcity into local colony instability & EmergenceEngine cascades
            if hab.scarcity_index >= 0.48:
                colony.local_instability = float(
                    min(1.35, colony.local_instability + 0.14 * hab.scarcity_index * dt)
                )
                sponsor = states_by_id.get(colony.sponsor_polity_id)
                if sponsor is not None:
                    sponsor.instability = float(min(1.5, sponsor.instability + 0.03 * hab.scarcity_index * dt))

                last_crisis = self._crisis_cooldown_yr.get(bid, -50.0)
                if hab.scarcity_index >= 0.58 and (year - last_crisis) >= 8.0:
                    self._crisis_cooldown_yr[bid] = year
                    origin_sector = "global:EnergyGrid" if worst_key == "exergy_eroi" else "global:HydroCELSS"
                    impacted_nodes: list[str] = []
                    if emergence_engine is not None:
                        impacted_nodes = emergence_engine._propagate_normal_accident_cascade(
                            origin_sector,
                            initial_severity=hab.scarcity_index,
                            states=states,
                        )
                    events.append({
                        "type": "celss_crisis",
                        "severity": "critical" if hab.scarcity_index >= 0.75 else "major",
                        "state_id": colony.sponsor_polity_id,
                        "state_name": sponsor.name if sponsor else None,
                        "body_id": bid,
                        "causes": ["celss_scarcity", "sandpile_criticality"],
                        "msg": (
                            f"CELSS Bottleneck on {colony.name}: {worst_key.replace('_', ' ').upper()} "
                            f"deficit (scarcity={hab.scarcity_index:.2f}, EROI={hab.eroi:.1f}) strained "
                            f"life-support loops ({len(impacted_nodes)} coupled sectors impacted)!"
                        ),
                    })
            else:
                colony.local_instability = float(max(0.03, colony.local_instability - 0.03 * dt))

            # Industrial surplus dividend from off-world PGM/metal refining boosts sponsor development slightly
            if depot.refined_metals_tons > 250.0 and colony.sponsor_polity_id in states_by_id:
                s_sp = states_by_id[colony.sponsor_polity_id]
                s_sp.development = float(min(1.0, s_sp.development + 0.004 * dt))

        # Blend terrestrial + off-world CELSS scarcity per polity for IdeologyDynamicsEngine
        for s in states:
            off_vals = polity_offworld_scarcities.get(s.id, [])
            if off_vals:
                self.scarcity_by_state[s.id] = round(
                    float(0.60 * home_scarcity + 0.40 * max(off_vals)), 4
                )
            else:
                self.scarcity_by_state[s.id] = round(home_scarcity, 4)

        return events

    def summary_dict(self) -> dict[str, Any]:
        max_err = max((h.mass_conservation_error_kg for h in self.habitats.values()), default=0.0)
        avg_closure = (
            float(np.mean([h.loop_closure_efficiency for h in self.habitats.values()]))
            if self.habitats
            else 0.0
        )
        avg_eroi = float(np.mean([h.eroi for h in self.habitats.values()])) if self.habitats else 0.0
        total_propellant = sum(d.propellant_lh2_lox_tons for d in self.depots.values())
        return {
            "active_habitat_count": len(self.habitats),
            "avg_loop_closure_efficiency": round(avg_closure, 4),
            "avg_offworld_eroi": round(avg_eroi, 2),
            "total_isru_propellant_tons": round(total_propellant, 1),
            "max_mass_conservation_error_kg": round(max_err, 8),
            "scarcity_by_body": dict(self.scarcity_by_body),
            "habitats": [h.to_dict() for h in self.habitats.values()],
            "isru_depots": [d.to_dict() for d in self.depots.values()],
        }
