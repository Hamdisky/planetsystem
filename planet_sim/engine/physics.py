"""
planet_sim/engine/physics.py
Radiative energy balance, atmospheric thermodynamics, and coupled planetary ODEs.
Models temperature, pressure, multi-gas chemistry (CO2, O2, H2O), sea level,
biomass biosphere dynamics, and habitability index.
"""

import math
from config import (
    SIGMA, SOLAR_CONST, GREENHOUSE_K, CO2_TO_PRESSURE, PRESSURE_BASE,
    TARGET_T, TARGET_P, TARGET_O2, GH_CO2_RATE, OX_RATE, WA_RATE,
    BIO_GROWTH_RATE, SDT_K_BASE
)


def habitability_score(T, P, O2, water, biomass):
    """
    Computes habitability index H in [0.0, 1.0] for complex technological life.
    Combines Gaussian penalties for temperature, pressure, oxygen, with linear bonuses
    for available surface water and supporting biomass.
    """
    t_score = math.exp(-((T - TARGET_T) / 48.0) ** 2)
    p_score = math.exp(-((P - TARGET_P) / 0.45) ** 2)
    o_score = math.exp(-((O2 - TARGET_O2) / 0.09) ** 2)
    w_score = min(1.0, max(0.0, water / 0.60))
    b_score = min(1.0, max(0.0, biomass / 0.70))
    
    return float(
        0.28 * t_score +
        0.22 * p_score +
        0.22 * o_score +
        0.14 * w_score +
        0.14 * b_score
    )


def predict_temperature(co2, albedo, mirror, water_vapor=0.05):
    """
    Predicts the radiative equilibrium surface temperature (Kelvin)
    given atmospheric CO2, surface albedo, and orbital mirror setting.
    """
    absorbed = SOLAR_CONST * (1.0 - albedo) / 4.0
    # Orbital mirror adjustment: -1.0 = +30% solar concentration; +1.0 = -30% solar deflection
    solar_flux = absorbed * max(0.01, 1.0 - 0.30 * mirror)
    t_blackbody = (solar_flux / SIGMA) ** 0.25
    gh_warming = GREENHOUSE_K * math.sqrt(max(0.0001, co2)) + 12.0 * math.sqrt(max(0.0001, water_vapor))
    return t_blackbody + gh_warming


class PlanetaryAtmosphere:
    """
    Atmospheric and environmental state of the sandbox planet.
    Integrates coupled differential equations across simulation time steps (dt).
    """

    def __init__(self):
        # Bare-bones uninhabitable planet at Year 0 (-58°C, 0.08 atm, 0.05% O2, 0% biomass/wildlife)
        self.temperature   = 215.0     # Kelvin (-58.15 C)
        self.pressure      = 0.08      # atm
        self.oxygen        = 0.0005    # fraction (0.05%)
        self.co2           = 0.060     # units
        self.water_liquid  = 0.040     # surface water coverage fraction
        self.water_vapor   = 0.010     # atmospheric moisture
        self.biomass       = 0.000     # ZERO plants or wildlife at Year 0
        self.albedo        = 0.50      # bare regolith/ice reflectivity
        self.sea_level     = 0.40      # elevation heightmap cutoff
        self.habitability  = habitability_score(
            self.temperature, self.pressure, self.oxygen,
            self.water_liquid, self.biomass
        )
        # Founders begin in modest starter habitable pods/domes (36 berths for 20 founders)
        self.habitat_capacity = 36.0
        self.last_habitat_growth_rate = 0.0

        # Finite planetary resource stocks & carrying-capacity bottlenecks
        # Accessible planetary crustal & deep-lithospheric ore/metals (tons); scales to support multi-trillion arcologies
        self.initial_mineral_stock_tons = 6.0e11
        self.mineral_stock_tons = 6.0e11
        self.offworld_metals_import_tons_yr = 0.0
        self.offworld_volatiles_import_tons_yr = 0.0
        self.energy_ceiling = 1.5e6
        self.water_food_ceiling = 2.5e6
        self.mineral_ceiling = 6.0e11
        self.resource_scarcity = 0.0
        self.limiting_factor = "habitat_pods"
        # Batch 13B: Directed R&D, Physical Material Floor, Jevons Rebound, & Overshoot Multiplier
        self.material_intensity = 1.0          # epsilon^{mat}_t
        self.material_floor = 0.14             # epsilon^{floor} > 0
        self.jevons_rebound = 0.35             # theta_{rebound}
        self.material_footprint_tons_yr = 0.0  # F^{mat}_t
        self.eco_overshoot_omega = 1.0         # Omega_{eco} in [0.55, 1.0]
        self.directed_rd_rate = 0.01           # dA/A = gamma_RD * L_RD / A^(1 - phi)

    def update(self, dt, gh_effort, ox_effort, wa_effort, mirror_setting, tech_scale, world):
        """
        Integrates one time step dt (in years).
        gh_effort: 0.0 to 1.0
        ox_effort: 0.0 to 1.0
        wa_effort: 0.0 to 1.0
        mirror_setting: -1.0 (warm) to +1.0 (cool)
        tech_scale: multiplier from civilization tech level (e.g. 0.3 + 0.5 * tech)
        """
        eff_tech_scale = tech_scale

        # 1. Update dynamic planetary albedo from the spatial world
        self.albedo = world.get_surface_albedo(self.temperature, self.biomass)
        
        # 2. Radiative equilibrium temperature target
        t_target = predict_temperature(self.co2, self.albedo, mirror_setting, self.water_vapor)
        # Thermal inertia: planetary surface relaxes towards equilibrium (tau ~ 25 years)
        thermal_rate = 0.04 * dt
        self.temperature += (t_target - self.temperature) * min(1.0, thermal_rate)
        
        # 3. CO2 Atmospheric Budget
        # Tech injections
        d_co2_in = GH_CO2_RATE * gh_effort * eff_tech_scale * dt
        # Natural outgassing if warm, balanced by carbonate-silicate weathering drawdown
        outgas = 0.0005 * max(0.0, (self.temperature - 260.0) / 40.0) * dt
        weathering = 0.0012 * max(0.0, self.co2 - 0.15) * (0.25 + self.water_liquid) * dt
        # Biosphere drawdown
        bio_drawdown = 0.0004 * self.biomass * (self.co2 / (self.co2 + 0.1)) * dt
        self.co2 = max(0.001, min(6.0, self.co2 + d_co2_in + outgas - bio_drawdown - weathering))
        
        # 4. Barometric Surface Pressure
        # Atmospheric mass increases with volatile gases
        target_pressure = PRESSURE_BASE + CO2_TO_PRESSURE * self.co2 + 0.80 * self.oxygen + 0.10 * self.water_vapor
        self.pressure += (target_pressure - self.pressure) * min(1.0, 0.05 * dt)
        self.pressure = max(0.01, min(4.0, self.pressure))
        
        # 5. Hydrological Cycle & Sea Level
        # Tech water release (aquifers, cometary delivery)
        d_wa = WA_RATE * wa_effort * eff_tech_scale * dt
        self.water_liquid += d_wa
        
        # Melting of finite permafrost / polar ice when temperature > freezing (tapers as polar ice depletes above 0.46)
        if self.temperature > 273.15:
            ice_reserve = max(0.0, 1.0 - self.water_liquid / 0.48)
            ice_melt = 0.0015 * min(2.0, (self.temperature - 273.15) / 20.0) * ice_reserve * dt
            self.water_liquid += ice_melt
            # Evaporation into atmospheric moisture
            evap = 0.002 * (self.water_liquid) * dt
            self.water_vapor = min(0.18, self.water_vapor + evap * 0.15)
        else:
            # Freezing into ice sheet
            freeze = 0.001 * max(0.0, (273.15 - self.temperature) / 30.0) * dt
            self.water_liquid = max(0.01, self.water_liquid - freeze)
            self.water_vapor = max(0.005, self.water_vapor - 0.001 * dt)
            
        self.water_liquid = max(0.01, min(1.0, self.water_liquid))
        
        # Sea level heightmap cutoff shifts with water volume
        self.sea_level = 0.28 + 0.32 * self.water_liquid + 0.10 * max(0.0, (self.temperature - 273.15) / 50.0)
        world.sea_level = self.sea_level
        
        # 6. Oxygen Production & Natural Mineral/Respiration Sink
        d_ox_tech = OX_RATE * ox_effort * eff_tech_scale * dt
        d_ox_bio = 0.0006 * self.biomass * min(1.0, self.co2 / 0.2) * dt
        d_ox_sink = 0.0024 * max(0.0, self.oxygen - 0.21) * dt
        self.oxygen = max(0.0001, min(0.40, self.oxygen + d_ox_tech + d_ox_bio - d_ox_sink))
        
        # 7. Biosphere & Biomass Evolution
        # Biomass flourishes when liquid water is abundant, temperature is temperate, and CO2 is available
        if 273.15 < self.temperature < 325.0 and self.water_liquid > 0.08 and self.pressure > 0.15:
            temp_fertility = math.exp(-((self.temperature - 293.0) / 25.0) ** 2)
            water_fertility = min(1.0, self.water_liquid / 0.35)
            growth = BIO_GROWTH_RATE * temp_fertility * water_fertility * (1.0 - self.biomass) * dt
            self.biomass = min(1.0, self.biomass + growth)
        else:
            # Die-off under hostile conditions (freezing, boiling, or desiccation)
            decay = 0.002 * dt
            self.biomass = max(0.0, self.biomass - decay)
            
        # 8. Habitability & Biome Refresh
        self.habitability = habitability_score(
            self.temperature, self.pressure, self.oxygen,
            self.water_liquid, self.biomass
        )
        world.update_biomes(self.temperature, self.biomass)
        
        return self.habitability

    def compute_resource_ceilings(
        self,
        tech_tier,
        tech_unlocked=None,
        offworld_metals_yr=0.0,
        offworld_volatiles_yr=0.0,
        orbital_solar_gw=0.0,
        ip_regime_rd_mult=1.0,
    ):
        """
        Computes coupled thermodynamic & material ceilings on population,
        scaling organically from outpost pods to Earth-like billions and
        2-trillion-scale planetary arcology/Dyson ceilings:
          1. Primary Energy / Exergy Ceiling
          2. Water & Closed-Loop Arcology Nutritional Ceiling
          3. Accessible + Recycled Structural Mineral Ceiling
        """
        unlocked = set(tech_unlocked or ())
        t_lvl = max(0.0, float(tech_tier))

        # 1. Primary Energy Ceiling
        e_cap = 1.5e6 * (1.0 + 3.5 * t_lvl)
        if unlocked & {"metallurgy", "steam", "combustion", "industrialization"}:
            e_cap += 1.8e7
        if unlocked & {"electricity", "solar_grid", "computing"}:
            e_cap += 8.0e8
        if unlocked & {"nuclear", "fission", "closed_loop_celss", "nuclear_thermal_drive"}:
            e_cap += 2.2e10
        if unlocked & {"fusion", "fusion_torch_drive"}:
            e_cap += 4.5e11
        if unlocked & {"dyson", "orbital_mirror", "antimatter", "smart_matter"}:
            e_cap += 1.95e12
        e_cap += max(0.0, float(orbital_solar_gw)) * 3.0e9

        # 2. Open-Air Viability & Water / Closed-Loop Arcology Food Ceiling
        p_ok = max(0.0, min(1.0, (self.pressure - 0.12) / 0.45))
        o2_ok = max(0.0, min(1.0, (self.oxygen - 0.04) / 0.12))
        t_ok = max(0.0, min(1.0, (self.temperature - 255.0) / 28.0))
        open_air_viability = (self.habitability ** 1.4) * p_ok * o2_ok * t_ok

        water_avail = max(0.05, 0.18 + self.water_liquid)
        hydroponic_food_cap = (2.5e6 + 4.5e7 * self.water_liquid) * (1.0 + 1.4 * t_lvl) + float(offworld_volatiles_yr) * 350.0
        if "closed_loop_celss" in unlocked or "biotech" in unlocked:
            hydroponic_food_cap += 2.5e10 * water_avail
        if "fusion" in unlocked and ("biotech" in unlocked or "closed_loop_celss" in unlocked):
            hydroponic_food_cap += 4.2e11 * water_avail
        if (unlocked & {"nanotech", "smart_matter"}) and (unlocked & {"dyson", "orbital_mirror", "fusion"}):
            hydroponic_food_cap += 3.6e12 * water_avail

        biosphere_food_cap = 1.6e9 * open_air_viability * (0.25 + 0.90 * self.biomass) * (1.0 + 1.15 * t_lvl)
        wf_cap = hydroponic_food_cap + biosphere_food_cap

        # 3. Structural Mineral Ceiling (near-closed-loop nanotech/smart-matter recycling + crustal/offworld stocks)
        recycle_bonus = (
            (0.35 if "closed_loop_celss" in unlocked else 0.0)
            + (0.65 if "nanotech" in unlocked else 0.0)
            + (0.90 if "smart_matter" in unlocked else 0.0)
        )
        tons_per_berth = max(0.16, 1.05 / (1.0 + 0.35 * t_lvl + recycle_bonus))
        open_air_timber_stone_cap = 1.2e9 * open_air_viability * (0.20 + 0.80 * self.biomass)
        min_cap = self.habitat_capacity + (max(0.0, self.mineral_stock_tons) / tons_per_berth) + open_air_timber_stone_cap

        self.energy_ceiling = float(max(36.0, e_cap))
        self.water_food_ceiling = float(max(36.0, wf_cap))
        self.mineral_ceiling = float(max(36.0, min_cap))
        return self.energy_ceiling, self.water_food_ceiling, self.mineral_ceiling, open_air_viability, tons_per_berth

    def update_habitat_capacity(
        self,
        dt,
        population,
        tech_tier,
        real_wage=1.0,
        ox_effort=0.05,
        era_index=0,
        tech_unlocked=None,
        offworld_metals_yr=0.0,
        offworld_volatiles_yr=0.0,
        orbital_solar_gw=0.0,
        ip_regime_rd_mult=1.0,
    ):
        """
        Expands pressurized pod/dome/arcology capacity H(t) subject to finite crustal
        mineral depletion, closed-loop recycling, energy ceilings, asteroid mining imports,
        and realistic 25,000-50,000 year multi-trillion arcology construction pacing.
        """
        if dt <= 0:
            self.last_habitat_growth_rate = 0.0
            return self.habitat_capacity

        self.offworld_metals_import_tons_yr = float(offworld_metals_yr)
        self.offworld_volatiles_import_tons_yr = float(offworld_volatiles_yr)
        unlocked = set(tech_unlocked or ())
        t_lvl = max(0.0, float(tech_tier))

        e_cap, wf_cap, min_cap, _oa, tons_per_berth = self.compute_resource_ceilings(
            t_lvl,
            tech_unlocked=unlocked,
            offworld_metals_yr=offworld_metals_yr,
            offworld_volatiles_yr=offworld_volatiles_yr,
            orbital_solar_gw=orbital_solar_gw,
        )

        # Replenish accessible mineral stock via deep lithosphere prospecting + off-world asteroid mining
        recycle_eff = min(
            0.985,
            0.34
            + 0.10 * t_lvl
            + (0.18 if "closed_loop_celss" in unlocked else 0.0)
            + (0.10 if "nanotech" in unlocked else 0.0)
            + (0.08 if "smart_matter" in unlocked else 0.0),
        )
        stock_frac = max(0.05, self.mineral_stock_tons / max(1.0e5, self.initial_mineral_stock_tons))
        crustal_discovery_yr = (
            45_000.0
            + (1.8e7 if "steel" in unlocked else 0.0)
            + (1.2e8 if "nanotech" in unlocked else 0.0)
        ) * (1.0 + 1.5 * t_lvl) * (stock_frac ** 0.35)
        maintenance_wear_yr = max(0.0, (self.habitat_capacity - 100.0)) * 0.0004 * (1.0 - recycle_eff) * min(1.0, stock_frac / 0.18)
        self.mineral_stock_tons = max(
            0.0,
            self.mineral_stock_tons + (crustal_discovery_yr + float(offworld_metals_yr) - maintenance_wear_yr) * dt,
        )

        old_h = max(20.0, self.habitat_capacity)
        utilization = min(1.35, float(population) / old_h)
        demand_pull = 0.32 + 1.10 * (utilization ** 0.85)
        tech_mult = 1.0 + 1.4 * t_lvl
        wage_mult = max(0.25, min(1.8, float(real_wage)))
        ls_mult = 0.75 + 0.90 * max(0.0, float(ox_effort))

        # Resource availability throttle: stops habitat blow-up when minerals, energy, or water run tight
        hard_res_cap = min(e_cap, wf_cap, min_cap)
        headroom = max(0.0, 1.0 - (old_h / max(36.0, hard_res_cap)))
        mineral_fill = min(1.0, self.mineral_stock_tons / max(5.0e4, old_h * tons_per_berth * 0.25))
        res_throttle = (headroom ** 0.65) * (0.15 + 0.85 * mineral_fill)

        # Batch 13B: Directed R&D (Jones/Aghion), Physical Material Floor, Jevons Rebound, & Overshoot Omega_eco
        phi_rd = 0.55
        l_rd = max(1.0, float(population) * (0.004 + 0.008 * min(1.0, t_lvl / 4.0)))
        a_stock = max(1.0, 1.0 + 2.5 * t_lvl)
        self.directed_rd_rate = float(max(0.002, min(0.18, 0.015 * float(ip_regime_rd_mult) * math.log1p(l_rd) / (a_stock ** (1.0 - phi_rd)))))
        prev_mat = self.material_intensity
        self.material_intensity = float(
            self.material_floor + (self.material_intensity - self.material_floor) * math.exp(-0.22 * self.directed_rd_rate * min(5.0, dt))
        )
        cost_saving = max(0.0, prev_mat - self.material_intensity)
        est_gdp_scale = max(1.0, float(population) * (1.0 + 0.8 * t_lvl))
        self.material_footprint_tons_yr = float(est_gdp_scale * self.material_intensity * (1.0 + self.jevons_rebound * cost_saving) * 4.5)
        co2_excess = max(0.0, (self.co2 - 0.12) / 0.50)
        mat_excess = max(0.0, (self.material_footprint_tons_yr - 5.0e10) / 1.5e11)
        self.eco_overshoot_omega = float(max(0.55, min(1.0, 1.0 - 0.25 * min(1.0, co2_excess) - 0.20 * min(1.0, mat_excess))))

        build_rate = 0.030 * demand_pull * tech_mult * wage_mult * ls_mult * res_throttle * self.eco_overshoot_omega
        hostile_gap = max(0.0, 0.55 - self.habitability)
        hostility_drag = 1.0 / (1.0 + (old_h / 1.8e7) * hostile_gap)

        # Smooth multi-scale construction taper:
        # < 300M: rapid early/industrial city growth; 300M -> 2T: multi-millennial arcology expansion (~25k-50k yrs)
        if old_h <= 3.0e8:
            scale_taper = 1.0
        else:
            log_above = math.log10(old_h) - math.log10(3.0e8)
            scale_taper = max(0.00068, math.exp(-1.95 * log_above))

        eff_rate = min(0.068, build_rate * hostility_drag) * scale_taper

        desired_new_h = old_h * math.exp(eff_rate * dt)
        delta_berths = max(0.0, desired_new_h - old_h)

        # Deduct actual structural metal cost from accessible mineral stock (cannot build without ore!)
        net_tons_needed = delta_berths * tons_per_berth * (1.0 - 0.60 * recycle_eff)
        if net_tons_needed > self.mineral_stock_tons and net_tons_needed > 0:
            affordable_ratio = self.mineral_stock_tons / net_tons_needed
            delta_berths *= affordable_ratio
            net_tons_needed = self.mineral_stock_tons

        self.mineral_stock_tons = max(0.0, self.mineral_stock_tons - net_tons_needed)
        self.habitat_capacity = float(max(20.0, min(2.2e12, old_h + delta_berths)))
        self.last_habitat_growth_rate = (math.log(self.habitat_capacity / old_h) / dt) if self.habitat_capacity > old_h else 0.0

    def overshoot_severity(self) -> float:
        """Canonical positive overshoot severity in [0.0, 0.45] (lower eco_overshoot_omega = worse overshoot)."""
        return float(max(0.0, min(1.0, 1.0 - float(getattr(self, "eco_overshoot_omega", 1.0)))))

    def home_scarcity_score(self) -> float:
        """Canonical terrestrial life-support + resource scarcity index in [0, 1]."""
        o2_def = max(0.0, (0.209 - float(self.oxygen)) / 0.209)
        h2o_def = max(0.0, (0.50 - float(self.water_liquid)) / 0.50)
        atmo_scar = 0.50 * (1.0 - float(self.habitability)) + 0.25 * o2_def + 0.25 * h2o_def
        res_scar = float(getattr(self, "resource_scarcity", 0.0))
        return float(max(0.0, min(1.0, 0.78 * atmo_scar + 0.22 * res_scar)))

        # Update planetary resource scarcity telemetry [0, 1]
        pop_pressure = float(population) / max(36.0, hard_res_cap)
        ore_depletion = max(0.0, 1.0 - (self.mineral_stock_tons / (0.35 * self.initial_mineral_stock_tons)))
        self.resource_scarcity = float(min(1.0, max(0.0, 0.65 * max(0.0, pop_pressure - 0.55) / 0.45 + 0.35 * ore_depletion)))

        bottlenecks = [
            ("minerals", min_cap),
            ("energy", e_cap),
            ("water_food", wf_cap),
            ("habitat_pods", self.habitat_capacity * 1.15),
        ]
        self.limiting_factor = min(bottlenecks, key=lambda kv: kv[1])[0]
        return self.habitat_capacity

    def carrying_capacity(
        self,
        tech_tier,
        era_index=0,
        tech_unlocked=None,
        offworld_metals_yr=0.0,
        offworld_volatiles_yr=0.0,
        orbital_solar_gw=0.0,
        ip_regime_rd_mult=1.0,
    ):
        """
        Calculates resource-restrained carrying capacity K(t):
        bounded smoothly by built habitats/arcologies + open-air biosphere AND finite energy, water/food, and mineral budgets (up to ~2T).
        """
        e_cap, wf_cap, min_cap, open_air_viability, _tpb = self.compute_resource_ceilings(
            tech_tier,
            tech_unlocked=tech_unlocked,
            offworld_metals_yr=offworld_metals_yr,
            offworld_volatiles_yr=offworld_volatiles_yr,
            orbital_solar_gw=orbital_solar_gw,
        )
        # Open-air habitable biosphere capacity (realistic up to ~12B on an Earth-like world; trillions require arcologies)
        planetary_k = 1.6e9 * open_air_viability * (0.25 + 0.75 * self.biomass) * (1.0 + 0.95 * max(0.0, float(tech_tier)))
        structural_k = self.habitat_capacity + planetary_k
        resource_k = min(e_cap, wf_cap, min_cap)
        return max(20.0, min(2.0e12, min(structural_k, resource_k)))

    def resources_dict(self):
        return {
            "mineral_stock_tons": round(self.mineral_stock_tons, 0),
            "initial_mineral_stock_tons": round(self.initial_mineral_stock_tons, 0),
            "mineral_stock_pct": round(100.0 * min(2.0, self.mineral_stock_tons / max(1.0, self.initial_mineral_stock_tons)), 1),
            "offworld_metals_import_tons_yr": round(self.offworld_metals_import_tons_yr, 1),
            "offworld_volatiles_import_tons_yr": round(self.offworld_volatiles_import_tons_yr, 1),
            "energy_ceiling": round(self.energy_ceiling, 0),
            "water_food_ceiling": round(self.water_food_ceiling, 0),
            "mineral_ceiling": round(self.mineral_ceiling, 0),
            "resource_scarcity": round(self.resource_scarcity, 3),
            "limiting_factor": self.limiting_factor,
        }
