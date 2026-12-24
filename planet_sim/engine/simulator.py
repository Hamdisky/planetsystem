"""
planet_sim/engine/simulator.py
The master simulation orchestrator integrating procedural world,
atmospheric physics, Turchin SDT cliodynamics, 26-tier tech tree,
memetics, JEPA autonomous agents, and geopolitics.
"""

import time
import math
import numpy as np
from config import MILESTONES
from engine.repo_loader import init_refinement_repos
from engine.planet import ProceduralWorld
from engine.physics import PlanetaryAtmosphere
from engine.cliodynamics import SDTEngine
from engine.memetics import MemeticEngine
from engine.agents import AgentPopulationManager
from engine.geopolitics import GeopoliticalManager
from engine.institutions import InstitutionsManager
from engine.spatial_network import SpatialNetworkEngine
from engine.urban_morphology import UrbanMorphologyEngine
from engine.knowledge_graph import PlanetaryKnowledgeGraph
from engine.optimizer import (
    solve_closed_form_equilibrium,
    compute_slider_recommendations,
    omnia_slsqp_optimize
)
from prior_loader import get_prior_space, get_dual_prior_substrate
from ideology_dynamics import IdeologyDynamicsEngine
from orgs_and_geniuses import OrgsAndGeniusesEngine
from emergence_engine import EmergenceEngine
from solar_system_engine import SolarSystemEngine
from celss_thermodynamics import CELSSThermodynamicsEngine
from spacer_demographics import SpacerDemographicsEngine
from tech_emergence import CombinatorialTechEngine
from interplanetary_law import InterplanetaryLawEngine
from llm_narrator import DeepSeekNarrator
from world_persistence import auto_checkpoint_if_milestone
from founding_lineages import FoundingLineageEngine
from era_progression import EraProgressionEngine
from economy_cpi import EconomyCPIEngine
from space_economy import SpaceEconomyEngine
from macro_economy import MacroEconomyEngine
from atmosphere_gcm import AtmosphericGCM


class PlanetSimulator:
    def __init__(self, seed=42, prior_run_tag=None, space_prior_run_tag=None, single_prior_mode=False):
        self.seed = seed
        self.prior_run_tag = prior_run_tag
        self.space_prior_run_tag = space_prior_run_tag
        self.single_prior_mode = bool(single_prior_mode)
        self.year = 0.0
        self.running = False
        self.speed = 4.0             # Years per second
        self.governance_mode = 'combined'  # 'player', 'civilization', 'combined'

        # Toggleable Real-Time Autopilot Administrator (per-domain granular toggles)
        self.autopilot = False
        self.autopilot_domains = {
            'terraforming': True,
            'economy': True,
            'utility': True,
            'diplomacy': True,
        }
        self._last_autopilot_year = -999.0
        self._autopilot_interval_years = 2.0
        self.autopilot_adjustments = 0
        self.autopilot_note = "Autopilot Off"
        
        # Player control slider inputs (Stone Age baseline: no artificial terraforming at Year 0)
        self.sliders = {
            'gh': 0.00,             # Greenhouse gas injection
            'ox': 0.00,             # Technological oxygen production
            'wa': 0.00,             # Water release
            'mir': 0.00,            # Solar management (-1 to +1)
            'tax': 0.05,            # Elite tax / tribute rate
            'welfare': 0.10         # Public goods / communal sharing
        }
        
        # Initialize Subsystems
        self.repo_status = init_refinement_repos()
        self.world = ProceduralWorld(seed=self.seed)
        self.atmosphere = PlanetaryAtmosphere()
        self.sdt = SDTEngine(n_init=20.0, e_init=2.0, w_init=1.0, s_init=1.0, psi_init=0.04)
        self.tech = CombinatorialTechEngine(seed=self.seed)
        self.memetics = MemeticEngine(rng_seed=self.seed + 77)
        self.memetics.init_state_memes(self.world.states)
        self.agents = AgentPopulationManager(self.world.cities, self.world.states, rng_seed=self.seed + 99)
        self.geopolitics = GeopoliticalManager(self.world.states)

        # Refinement Engines (Institutional ABM, Rules-as-Code, Spatial Econometrics, UrbanMorph, RDF KG)
        self.era = EraProgressionEngine()
        self.kg = PlanetaryKnowledgeGraph(self.world.states)
        self.geopolitics.attach_kg(self.kg)
        self.institutions = InstitutionsManager(self.world.states, seed=self.seed, formal_active=False)
        self.spatial_network = SpatialNetworkEngine(self.world, seed=self.seed)
        self.urban = UrbanMorphologyEngine(self.world.cities, seed=self.seed)

        # Batch 1 Engines (Dual-Bundle Prior Embeddings: Doctrinal + Space Economy channels kept strictly isolated)
        self.dual_prior = get_dual_prior_substrate(
            doctrinal_run_tag=self.prior_run_tag,
            space_economy_run_tag=self.space_prior_run_tag,
            single_run_mode=self.single_prior_mode,
        )
        self.prior = self.dual_prior.doctrinal
        self.space_prior = self.dual_prior.space_economy
        self.prior_run_tag = self.dual_prior.doctrinal_run_tag
        self.space_prior_run_tag = self.dual_prior.space_economy_run_tag
        self.ideology = IdeologyDynamicsEngine(self.world.states, prior_space=self.prior, seed=self.seed)
        self.orgs_geniuses = OrgsAndGeniusesEngine(self.world.states, prior_space=self.prior, seed=self.seed)
        self.emergence = EmergenceEngine(self.world.states, prior_space=self.prior, seed=self.seed)

        # Batch 2 Engines (Multi-Body Solar System, CELSS/ISRU, Spacer Demographics, Space Law Pluralism)
        self.solar_system = SolarSystemEngine(self.world.states, seed=self.seed)
        self.celss = CELSSThermodynamicsEngine(seed=self.seed)
        self.spacers = SpacerDemographicsEngine(seed=self.seed)
        self.space_law = InterplanetaryLawEngine(self.world.states, seed=self.seed)

        # Batch 3: Optional Grounded DeepSeek Narrator (Default: Off) & Checkpoint Guard
        self.narrator = DeepSeekNarrator()
        self._last_checkpoint_year = -100.0
        self.auto_checkpoints_enabled = True
        self._last_fast_slow_step_year = -100.0
        self.lineages = FoundingLineageEngine(seed=self.seed, kg=self.kg)
        self.economy = EconomyCPIEngine()
        self.macro = MacroEconomyEngine(seed=self.seed)
        self.atmosphere_gcm = AtmosphericGCM(lon_res=128, lat_res=64, seed=self.seed)
        self.space_economy = SpaceEconomyEngine(
            seed=self.seed,
            prior_space=self.space_prior,
            prior_run_tag=self.space_prior_run_tag,
        )
        self.effective_K = self.atmosphere.carrying_capacity(
            self.tech.total_tech_level, era_index=self.era.era_index, tech_unlocked=self.tech.unlocked
        )
        self._last_macro_step_year = -100.0
        
        # Time-series history buffers for frontend charts
        self.chart_history = {
            'years': [],
            'temperature': [],
            'pressure': [],
            'oxygen': [],
            'water': [],
            'biomass': [],
            'habitability': [],
            'population': [],
            'carrying_capacity': [],
            'instability': [],
            'real_wages': [],
            'fiscal_health': []
        }

        # Log genesis
        self.geopolitics.log_event(
            0.0, 'genesis', 'major',
            "Bare-Bones Landing (Year 0): 20 Founders (10M, 10F) landed on an uninhabitable world (-58°C, 0.08 atm, 0% biomass) inside 36 starter pod berths."
        )

    def trigger_god_mode_event(self, event_name):
        """Executes sandbox divine intervention."""
        if event_name == 'meteor':
            self.atmosphere.temperature = max(180.0, self.atmosphere.temperature - 20.0)
            self.atmosphere.albedo = min(0.85, self.atmosphere.albedo + 0.20)
            self.sdt.N *= 0.85
            self.sdt.psi = min(1.5, self.sdt.psi + 0.35)
            self.geopolitics.log_event(
                self.year, 'disaster', 'critical',
                "CATACLYSM: Kinetic meteor impact struck northern hemisphere! Dust cloud obscuring insolation."
            )
        elif event_name == 'volcano':
            self.atmosphere.co2 += 0.40
            self.atmosphere.temperature += 6.0
            self.geopolitics.log_event(
                self.year, 'volcano', 'major',
                "SUPERVOLCANO: Continental mantle plume ruptured! Massive CO2 and basaltic degassing reported."
            )
        elif event_name == 'solar_flare':
            self.sdt.psi = min(1.5, self.sdt.psi + 0.20)
            self.geopolitics.log_event(
                self.year, 'flare', 'major',
                "CORONAL MASS EJECTION: High-energy geomagnetic storm crippled satellite telemetry."
            )
        elif event_name == 'redistribution':
            self.sdt.S = min(10.0, self.sdt.S + 2.0)
            self.sdt.W = min(2.5, self.sdt.W + 0.30)
            self.sdt.psi = max(0.02, self.sdt.psi - 0.30)
            self.geopolitics.log_event(
                self.year, 'reform', 'major',
                "SOCIETAL REFORM: Sweeping wealth redistribution and infrastructure grants pacified unrest."
            )
        elif event_name == 'tech_leap':
            self.tech.accumulated_points += 15000.0
            self.geopolitics.log_event(
                self.year, 'leap', 'minor',
                "ARCHITECTURAL INSPIRATION: Spontaneous scientific renaissance infused 15,000 research points.",
                causes=['technological_research']
            )
        elif event_name == 'black_swan':
            ev = self.emergence._trigger_black_swan(
                self.year, self.world.states, self.atmosphere, self.sdt, self.ideology, self.kg
            )
            self.geopolitics.log_event(
                self.year, ev['type'], ev['severity'], ev['msg'],
                state_name=ev.get('state_name'),
                causes=ev.get('causes')
            )
        elif event_name == 'spawn_genius':
            hub_state = max(self.world.states, key=lambda s: s.population)
            g = self.orgs_geniuses._spawn_genius(hub_state, self.year)
            ev = self.orgs_geniuses._execute_paradigm_shift(
                g, hub_state, self.year, self.ideology, self.institutions, self.kg
            )
            self.geopolitics.log_event(
                self.year, ev['type'], ev['severity'], ev['msg'],
                state_name=ev.get('state_name'),
                causes=ev.get('causes')
            )
        elif event_name == 'launch_colony':
            order = [
                'thurayya', 'cislunar_depot', 'ares_basin', 'belt_transfer_hub',
                'low_orbit_ring', 'L1_mirror_hub', 'L4_shipyard',
                'jovian_titan', 'vulcan_forge', 'helios_ice_moon'
            ]
            target_bid = next((b for b in order if b not in self.solar_system.colonies), None)
            if target_bid:
                sponsor = max(self.world.states, key=lambda s: s.development)
                ev = self.solar_system.found_colony(
                    target_bid, sponsor, year=self.year, initial_pop=3200.0,
                    ideology_engine=self.ideology, orgs_engine=self.orgs_geniuses, kg=self.kg
                )
                if ev:
                    col = self.solar_system.colonies[target_bid]
                    self.celss.ensure_colony_habitat(col, self.solar_system.bodies[target_bid])
                    self.spacers.ensure_cohort(col, self.solar_system.bodies[target_bid])
                    self.space_law.ensure_body_regime(col, self.ideology)
                    self.geopolitics.log_event(
                        self.year, ev['type'], ev['severity'], ev['msg'],
                        state_name=ev.get('state_name'),
                        causes=ev.get('causes')
                    )
        elif event_name == 'bootstrap_orbital_cloud':
            for tid in ('electricity', 'computers', 'steel', 'rocketry'):
                if tid not in self.tech.unlocked:
                    self.tech.unlocked.add(tid)
            if hasattr(self.tech, '_recompute_tech_levels'):
                self.tech._recompute_tech_levels()
            else:
                self.tech.total_tech_level = float(
                    sum(self.tech.catalog[t]['boost'] for t in self.tech.unlocked if t in self.tech.catalog)
                )
            if 'cislunar_depot' not in self.solar_system.colonies:
                sponsor = max(self.world.states, key=lambda s: s.development)
                ev = self.solar_system.found_colony(
                    'cislunar_depot', sponsor, year=self.year, initial_pop=4500.0,
                    ideology_engine=self.ideology, orgs_engine=self.orgs_geniuses, kg=self.kg
                )
                if ev:
                    col = self.solar_system.colonies['cislunar_depot']
                    self.celss.ensure_colony_habitat(col, self.solar_system.bodies['cislunar_depot'])
                    self.spacers.ensure_cohort(col, self.solar_system.bodies['cislunar_depot'])
                    self.space_law.ensure_body_regime(col, self.ideology)
            if 'cislunar_depot' in self.celss.depots:
                self.celss.depots['cislunar_depot'].propellant_lh2_lox_tons += 25_000.0
            self.solar_system.annual_volatiles_mined_tons = max(self.solar_system.annual_volatiles_mined_tons, 18_000.0)
            self.solar_system.annual_metals_mined_tons = max(self.solar_system.annual_metals_mined_tons, 45_000.0)
            self.geopolitics.log_event(
                self.year, 'space_economy', 'major',
                "CIS-LUNAR & ORBITAL CLOUD SURGE: Commissioned lunar LOX/LH2 propellant depot and 24/7 orbital solar-compute arrays.",
                causes=['cislunar_k_factor_arbitrage', 'technological_research']
            )
        elif event_name == 'utility_shift_commons':
            msg = self.macro.shift_class_utility('commons')
            self.geopolitics.log_event(self.year, 'reform', 'major', msg, causes=['meme_pressure'])
        elif event_name == 'utility_shift_syndicate':
            msg = self.macro.shift_class_utility('syndicate')
            self.geopolitics.log_event(self.year, 'reform', 'major', msg, causes=['wealth_inequality_r_gt_g'])
        elif event_name == 'banking_panic':
            msg = self.macro.trigger_banking_panic(self.year)
            self.sdt.psi = min(1.5, self.sdt.psi + 0.14)
            self.geopolitics.log_event(self.year, 'crisis', 'critical', msg, causes=['high_psi_crisis'])
        elif event_name == 'form_monetary_union':
            msg = self.macro.activate_monetary_union(self.year, reason='Sandbox Monetary Compact')
            self.geopolitics.log_event(self.year, 'reform', 'major', msg, causes=['diplomatic_alignment'])
        elif event_name == 'proclaim_one_world_gov':
            ow_ev = self.institutions.proclaim_one_world_government(
                self.world.states, self.year, reason='Planetary Constituent Assembly'
            )
            if ow_ev:
                self.geopolitics.log_event(
                    self.year, ow_ev['type'], ow_ev['severity'], ow_ev['msg'],
                    causes=ow_ev.get('causes')
                )
            if not self.macro.monetary_union_active:
                mu_msg = self.macro.activate_monetary_union(self.year, reason='One-World Government Charter')
                self.geopolitics.log_event(self.year, 'reform', 'major', mu_msg, causes=['constitutional_moment'])

    def __getstate__(self):
        st = self.__dict__.copy()
        st['dual_prior'] = None
        st['prior'] = None
        st['space_prior'] = None
        return st

    def __setstate__(self, state):
        self.__dict__.update(state)
        try:
            dp = get_dual_prior_substrate(
                doctrinal_run_tag=getattr(self, 'prior_run_tag', None),
                space_economy_run_tag=getattr(self, 'space_prior_run_tag', None),
                single_run_mode=bool(getattr(self, 'single_prior_mode', False)),
            )
            self.dual_prior = dp
            self.prior = dp.doctrinal
            self.space_prior = dp.space_economy
            if getattr(self, 'ideology', None) is not None:
                self.ideology.prior = dp.doctrinal
            if getattr(self, 'orgs_geniuses', None) is not None:
                self.orgs_geniuses.prior = dp.doctrinal
            if getattr(self, 'emergence', None) is not None:
                self.emergence.prior = dp.doctrinal
            if getattr(self, 'space_economy', None) is not None:
                self.space_economy.corpus_prior = dp.space_economy
        except Exception:
            pass

    def _step_autopilot_administrator(self):
        """
        Lightweight O(1) Autopilot Administrator running every ~2 simulated years.
        Continuously tunes atmospheric terraforming and socioeconomic policy levers
        to sustain population growth, tech research, economic surplus, and expansion.
        """
        if not self.autopilot:
            return
        if (self.year - self._last_autopilot_year) < self._autopilot_interval_years:
            return
        self._last_autopilot_year = self.year
        self.autopilot_adjustments += 1

        atm = self.atmosphere
        sdt = self.sdt
        actions = []

        # 1. Atmospheric & Terraforming Targets (T ~ 288.15 K, P ~ 1.00 atm, O2 ~ 0.21, H2O ~ 0.44)
        # Keep water_liquid near 0.44 so habitability thrives without drowning coastal cities
        target_p = 1.00
        target_t = 288.15
        target_o2 = 0.21
        target_wa = 0.44

        # CO2 / Greenhouse gas
        target_co2 = max(0.05, (target_p - 0.12 - 0.80 * atm.oxygen) / 0.65)
        co2_gap = target_co2 - atm.co2
        if atm.temperature > 296.0:
            rec_gh = 0.0
        elif co2_gap > 0.18:
            rec_gh = 0.92
        elif co2_gap > 0.01:
            rec_gh = max(0.05, min(0.85, co2_gap / 0.22))
        else:
            rec_gh = 0.0

        # Oxygen production
        o2_gap = target_o2 - atm.oxygen
        if o2_gap <= 0.004:
            rec_ox = 0.02
        elif o2_gap > 0.08:
            rec_ox = 0.95
        else:
            rec_ox = max(0.05, min(0.90, o2_gap / 0.09))

        # Water delivery (gentle near target to avoid flooding)
        wa_gap = target_wa - atm.water_liquid
        if wa_gap <= 0.005:
            rec_wa = 0.0
        elif wa_gap > 0.15:
            rec_wa = 0.85
        else:
            rec_wa = max(0.04, min(0.75, wa_gap / 0.18))

        # Orbital mirror (-1.0 = warm, +1.0 = cool)
        t_err = target_t - atm.temperature
        rec_mir = max(-1.0, min(1.0, -t_err / 18.0))

        if atm.temperature < 275.0:
            actions.append("Warming Qamar")
        elif atm.temperature > 295.0:
            actions.append("Cooling Qamar")
        if atm.oxygen < 0.16:
            actions.append("Boosting O2")

        # 2. Socioeconomic & Civilizational Expansion Policy (Wages W, PSI, Fiscal S, Tech)
        e_baseline = max(2.0, 0.0085 * sdt.N)
        e_ratio = sdt.E / e_baseline

        # Elite tax: curb elite overproduction only when fiscal health S is healthy,
        # otherwise keep tax moderate so state fiscal revenue stays strong
        rec_tax = self.sliders['tax']
        if e_ratio > 1.22 and sdt.S > 0.90:
            rec_tax = min(0.42, max(0.16, 0.16 + 0.20 * (e_ratio - 1.0)))
        elif sdt.S < 0.85:
            rec_tax = max(0.06, min(0.14, rec_tax - 0.04))
        elif e_ratio < 0.90:
            rec_tax = max(0.08, rec_tax - 0.03)
        else:
            rec_tax = max(0.10, min(0.22, rec_tax))

        # Welfare / Public Goods: counter PSI stress & wage immiseration, support stable research
        immiseration = max(0.0, (1.05 / max(0.15, sdt.W)) - 1.0)
        psi_pressure = max(0.0, sdt.psi - 0.14)
        rec_welfare = min(0.70, max(0.18, 0.20 + 0.45 * immiseration + 0.65 * psi_pressure))

        if sdt.psi > 0.35:
            actions.append("Pacifying PSI")
        elif sdt.W < 1.0:
            actions.append("Raising Wages")
        else:
            actions.append("Expanding Civ & Tech")

        # Smooth exponential blend toward target settings gated by modular autopilot domains
        doms = getattr(self, 'autopilot_domains', {'terraforming': True, 'economy': True, 'utility': True, 'diplomacy': True})
        blend = 0.45
        if doms.get('terraforming', True):
            self.sliders['gh'] = round(self.sliders['gh'] + (rec_gh - self.sliders['gh']) * blend, 3)
            self.sliders['ox'] = round(self.sliders['ox'] + (rec_ox - self.sliders['ox']) * blend, 3)
            self.sliders['wa'] = round(self.sliders['wa'] + (rec_wa - self.sliders['wa']) * blend, 3)
            self.sliders['mir'] = round(self.sliders['mir'] + (rec_mir - self.sliders['mir']) * blend, 2)
        if doms.get('economy', True):
            # Utility optimization nudges tax/welfare toward the concave social utility optimum
            if doms.get('utility', True) and hasattr(self, 'macro'):
                debt_r = float(getattr(self.macro, 'planet_debt_to_gdp', 0.0))
                if debt_r > 0.55:
                    rec_tax = min(0.45, rec_tax + 0.05)
                    rec_welfare = max(0.14, rec_welfare - 0.04)
                    actions.append("Concave Utility: Curbing Debt")
                elif float(getattr(self.macro, 'planet_r_minus_g', 0.0)) > 0.04:
                    rec_welfare = min(0.72, rec_welfare + 0.05)
                    actions.append("Concave Utility: Balancing C/L")
            self.sliders['tax'] = round(self.sliders['tax'] + (rec_tax - self.sliders['tax']) * blend, 2)
            self.sliders['welfare'] = round(self.sliders['welfare'] + (rec_welfare - self.sliders['welfare']) * blend, 2)
        if doms.get('diplomacy', True) and hasattr(self, 'geopolitics'):
            for pair in list(self.geopolitics.relations.keys()):
                if self.geopolitics.relations[pair] < 20.0:
                    self.geopolitics.relations[pair] = min(50.0, self.geopolitics.relations[pair] + 2.0)

        self.autopilot_note = " | ".join(actions[:3]) if actions else "Maintaining Equilibrium"

    def update(self, dt, fast_skip=False, heavy_interval=12.0):
        """Executes one simulation step over dt years. `fast_skip=True` throttles non-ODE graph/Z3 passes for multi-millennium skips."""
        if not self.running or dt <= 0:
            return

        self.year += dt
        tick_events = []
        run_heavy_graph_pass = True
        dt_heavy = dt
        if fast_skip:
            last_h = getattr(self, '_last_fast_slow_step_year', -100.0)
            if (self.year - last_h) >= heavy_interval:
                dt_heavy = max(dt, self.year - max(0.0, last_h))
                self._last_fast_slow_step_year = self.year
            else:
                run_heavy_graph_pass = False

        # 0. Real-Time Autopilot Administrator (throttled every ~2 sim years)
        if self.autopilot:
            self._step_autopilot_administrator()

        # 1. Institutional Legal Modifiers & Effective Governance Sliders
        inst_mods = self.institutions.planetary_aggregate_modifiers(self.world.states)
        civ_des = self.memetics.compute_civilization_desired_sliders(self.world.states, self.atmosphere)
        # Statutory environmental caps constrain autonomous civilization actions
        civ_des['gh'] = round(min(1.0, civ_des['gh'] * inst_mods.get('env_cap_gh', 1.0)), 3)
        civ_des['ox'] = round(min(1.0, civ_des['ox'] * inst_mods.get('env_cap_ox', 1.0)), 3)
        civ_des['wa'] = round(min(1.0, civ_des['wa'] * inst_mods.get('env_cap_wa', 1.0)), 3)
        civ_des['mir'] = round(max(-1.0, min(1.0, civ_des['mir'] * inst_mods.get('env_cap_mir', 1.0))), 3)

        aw = civ_des.get('avg_awareness', 0.1)

        if self.autopilot or self.governance_mode == 'player':
            eff_gh = self.sliders['gh']
            eff_ox = self.sliders['ox']
            eff_wa = self.sliders['wa']
            eff_mir = self.sliders['mir']
        elif self.governance_mode == 'civilization':
            eff_gh = civ_des['gh']
            eff_ox = civ_des['ox']
            eff_wa = civ_des['wa']
            eff_mir = civ_des['mir']
        else:  # 'combined'
            eff_gh = (1.0 - aw) * self.sliders['gh'] + aw * civ_des['gh']
            eff_ox = (1.0 - aw) * self.sliders['ox'] + aw * civ_des['ox']
            eff_wa = (1.0 - aw) * self.sliders['wa'] + aw * civ_des['wa']
            eff_mir = (1.0 - aw) * self.sliders['mir'] + aw * civ_des['mir']

        # Tax & welfare bounded by enacted statutory law
        self.sdt.elite_tax = min(self.sliders['tax'], inst_mods.get('tax_max', 1.0))
        self.sdt.public_goods = max(self.sliders['welfare'], inst_mods.get('welfare_min', 0.0))

        # 2. Combinatorial Technology Discovery DAG & Terraforming Scale
        tech_dt = dt * inst_mods.get('research_mult', 1.0)
        tech_events = self.tech.update(
            tech_dt, self.sdt.N, self.sdt.psi,
            year=self.year,
            states=self.world.states,
            atmosphere=self.atmosphere,
            solar_system=self.solar_system,
            celss_engine=self.celss,
            spacer_engine=self.spacers,
            ideology_engine=self.ideology,
            orgs_engine=self.orgs_geniuses,
            institutions_mgr=self.institutions,
            spatial_network=self.spatial_network,
            space_economy=self.space_economy,
            kg=self.kg,
        )
        for ev in tech_events:
            self.geopolitics.log_event(
                self.year, 'tech', ev['severity'], ev['msg'],
                causes=ev.get('causes', ['technological_research'])
            )
            
        tech_scale = 0.30 + 0.50 * self.tech.total_tech_level

        # 2B. Advance standard Keplerian binary orbital phase (Qamar & Thurayya)
        self.solar_system.step_binary_orbit(dt)

        # 3. Planetary Physics ODE Integration (substepped if dt > 5.0 for thermal/hydrological stability)
        phys_rem = dt
        while phys_rem > 1e-6:
            p_dt = min(5.0, phys_rem)
            self.atmosphere.update(
                p_dt, eff_gh, eff_ox, eff_wa, eff_mir,
                tech_scale, self.world,
            )
            phys_rem -= p_dt

        # 4. Check for Sea-Level Flooding of Cities
        flood_events = self.world.check_city_flooding() if ((not fast_skip) or run_heavy_graph_pass) else []
        for ev in flood_events:
            severity = 'critical' if ev['type'] == 'flood' else 'minor'
            st_obj = self.world.states[ev['state_id']] if ev['state_id'] < len(self.world.states) else None
            self.geopolitics.log_event(
                self.year, ev['type'], severity, ev['msg'],
                state_name=st_obj.name if st_obj else None,
                causes=['sea_level_rise', 'climate_shock']
            )

        # 5. Emergent Phase Descriptor & Continuous Coupled Carrying Capacity K(t)
        era_ev = self.era.step(
            self.year, self.sdt.N, self.sdt.W, self.tech.unlocked,
            habitability=self.atmosphere.habitability,
            offworld_colonies=len(self.solar_system.colonies),
        )
        if era_ev:
            self.geopolitics.log_event(
                self.year, era_ev['type'], era_ev['severity'], era_ev['msg'],
                causes=era_ev.get('causes')
            )
            tick_events.append(era_ev)

        old_k = max(20.0, self.effective_K)
        offworld_metals_yr = getattr(self.solar_system, 'annual_metals_mined_tons', 0.0)
        offworld_vols_yr = getattr(self.solar_system, 'annual_volatiles_mined_tons', 0.0)
        orbital_solar_gw = getattr(getattr(self.space_economy, 'compute_heat', None), 'orbital_solar_gw', 0.0)
        _ip_rd = float((getattr(self.tech, 'ip_regime_state', None) or {}).get('artifact_rd_mult', 1.0))
        self.atmosphere.update_habitat_capacity(
            dt, self.sdt.N, self.tech.total_tech_level,
            real_wage=self.sdt.W, ox_effort=eff_ox,
            tech_unlocked=self.tech.unlocked,
            offworld_metals_yr=offworld_metals_yr,
            offworld_volatiles_yr=offworld_vols_yr,
            orbital_solar_gw=orbital_solar_gw,
            ip_regime_rd_mult=_ip_rd,
        )
        k_target = self.atmosphere.carrying_capacity(
            self.tech.total_tech_level,
            tech_unlocked=self.tech.unlocked,
            offworld_metals_yr=offworld_metals_yr,
            offworld_volatiles_yr=offworld_vols_yr,
            orbital_solar_gw=orbital_solar_gw,
        )
        # Smooth K(t) tracking avoids any discontinuous jumps
        self.effective_K += (k_target - self.effective_K) * min(1.0, 0.15 * dt)
        K = max(20.0, self.effective_K)
        k_growth_rate = ((K - old_k) / max(1.0, old_k * dt)) if dt > 0 else 0.0
        sdt_rem = dt
        sdt_events = []
        macro_edu = float(getattr(self.macro, 'planet_education', 0.12)) if hasattr(self, 'macro') else 0.12
        macro_mpl = float(getattr(self.macro, 'planet_mpl_wage', 1.0)) if (hasattr(self, 'macro') and self.macro.settlements) else None
        macro_debt = float(getattr(self.macro, 'planet_debt_to_gdp', 0.0)) if hasattr(self, 'macro') else 0.0
        # Separate true urbanization (tech + development) from crowding ratio N/K (D-04)
        avg_dev = (sum(s.development for s in self.world.states) / max(1, len(self.world.states))) if self.world.states else 0.0
        urban_frac = min(1.0, max(0.0, 0.55 * avg_dev + 0.45 * self.tech.progress_fraction()))
        while sdt_rem > 1e-6:
            s_dt = min(4.0, sdt_rem)
            sdt_events.extend(self.sdt.step(
                s_dt, K, year=self.year,
                pop_mult=inst_mods.get('pop_growth_mult', 1.0),
                elite_mult=inst_mods.get('elite_accum_mult', 1.0),
                habitability=self.atmosphere.habitability,
                k_growth_rate=k_growth_rate,
                resource_scarcity=getattr(self.atmosphere, 'resource_scarcity', 0.0),
                education_level=macro_edu,
                urbanization=urban_frac,
                mpl_target_wage=macro_mpl,
                debt_to_gdp=macro_debt,
            ))
            sdt_rem -= s_dt
        for ev in sdt_events:
            self.geopolitics.log_event(
                self.year, ev['type'], ev['severity'], ev['msg'],
                causes=['high_psi_crisis', 'counter_elite_surge']
            )

        # 6. Distribute Macro Civilization to Fictional States & Active Dry Cities
        # Incorporate organic local productivity, resource endowments, & trade centrality so states evolve naturally
        state_econ_weight = {}
        for s in self.world.states:
            s_cities = [c for c in self.world.cities if c.state_id == s.id and not getattr(c, 'abandoned', False)]
            prod_avg = 1.0
            if hasattr(self, 'macro') and self.macro.settlements and s_cities:
                p_vals = [
                    self.macro.settlements[f"hamdi-{c.id}"].productivity_a
                    for c in s_cities if f"hamdi-{c.id}" in self.macro.settlements
                ]
                if p_vals:
                    prod_avg = sum(p_vals) / len(p_vals)
            # Local geographic endowment + city count + endogenous productivity A_i
            city_factor = max(0.35, len(s_cities) / 2.0)
            state_econ_weight[s.id] = max(0.12, (0.45 + s.development) * (0.65 + 0.55 * prod_avg) * city_factor)

        total_w = sum(state_econ_weight.values()) or 1.0
        for s in self.world.states:
            w = state_econ_weight[s.id]
            s.population = self.sdt.N * (w / total_w)
            s.elites = self.sdt.E * (w / total_w)
            # Per-state heterogeneous real wages & fiscal health from macro.settlements (D-03)
            st_setts = [ms for ms in self.macro.settlements.values() if ms.state_id == s.id] if (hasattr(self, 'macro') and self.macro.settlements) else []
            if st_setts:
                sw_tot = sum(max(1.0, ms.population) for ms in st_setts) or 1.0
                s.real_wages = float(sum(ms.mpl_real_wage * max(1.0, ms.population) for ms in st_setts) / sw_tot)
                avg_d = float(sum(ms.debt_to_gdp * max(1.0, ms.population) for ms in st_setts) / sw_tot)
                s.fiscal_health = float(max(0.05, self.sdt.S * max(0.25, 1.0 - 0.35 * min(1.5, avg_d))))
            else:
                s.real_wages = self.sdt.W
                s.fiscal_health = self.sdt.S
            # Blend planetary SDT stress with local state spillover & institutional stability
            s_rol = self.institutions.systems[s.id].rule_of_law_index()
            local_psi = 0.70 * self.sdt.psi + 0.30 * max(0.0, s.instability - 0.04 * s_rol * dt)
            s.instability = round(max(0.0, min(1.5, local_psi)), 4)

            # Urbanization and development progression (locally modulated by state productivity & endowments)
            dev_mult = self.institutions.systems[s.id].aggregate_modifiers().get('development_mult', 1.0)
            rel_prod = state_econ_weight[s.id] / (total_w / max(1, len(self.world.states)))
            target_dev = max(0.05, min(1.0, (0.35 * urban_frac + 0.65 * min(1.0, self.tech.progress_fraction() * 1.5)) * max(0.15, 1.0 - s.instability) * dev_mult * max(0.55, min(1.45, rel_prod))))
            s.development += (target_dev - s.development) * min(1.0, 0.10 * dt)

        # Distribute each state's population & development across its non-abandoned dry settlements
        for s in self.world.states:
            state_cities = [c for c in self.world.cities if c.state_id == s.id and not getattr(c, 'abandoned', False)]
            if not state_cities:
                continue
            cw = [max(0.08, c.development) for c in state_cities]
            cw_sum = sum(cw) or 1.0
            for c, w_c in zip(state_cities, cw):
                c.population = max(1.0, s.population * (w_c / cw_sum))
                c.development = float(max(0.05, min(1.0, 0.75 * c.development + 0.25 * s.development)))
        for c in self.world.cities:
            if getattr(c, 'abandoned', False):
                c.population = 0

        # 7. Memetics, Ideology Diffusion, and Awareness
        meme_events = self.memetics.update(dt, self.year, self.world.states, flood_events, self.tech)
        for ev in meme_events:
            self.geopolitics.log_event(
                self.year, ev['type'], ev['severity'], ev['msg'],
                causes=['climate_shock' if flood_events else 'meme_pressure']
            )

        # 8. Institutional Representation, Parliaments, Courts & Constitutional Moments (gated by Classical Era)
        if run_heavy_graph_pass:
            debt_by_state = {}
            rg_by_state = {}
            if hasattr(self, 'macro') and self.macro.settlements:
                for st_obj in self.world.states:
                    st_setts = [ms for ms in self.macro.settlements.values() if ms.state_id == st_obj.id]
                    if st_setts:
                        debt_by_state[st_obj.id] = sum(ms.debt_to_gdp for ms in st_setts) / len(st_setts)
                        rg_by_state[st_obj.id] = sum(ms.r_minus_g for ms in st_setts) / len(st_setts)
            _m_diag = self.macro.summary_dict().get('diagnostics_13a', {}) if hasattr(self, 'macro') else {}
            _pil = _m_diag.get('institutional_pillars', {})
            # Compute single canonical unearned_rent_ratio (asteroid/chokepoint windfalls) for resource-curse coupling
            _choke = float(getattr(self.space_economy, 'chokepoint_monopoly_index', 0.0))
            _metals_in = float(getattr(self.solar_system, 'annual_metals_mined_tons', 0.0))
            _unearned_rent = float(min(1.0, 0.45 * _choke + 0.35 * min(1.0, _metals_in / 5.0e6)))
            _active_wars = getattr(self.geopolitics, 'active_wars', set())
            _b_ledger = _m_diag.get('biophysical_trade_ledger', {})
            _ue_edges = int(_b_ledger.get('unequal_exchange_edges', 0))
            _exp_frontier = float(min(1.0, 0.14 * len(self.solar_system.colonies) + 0.25 * min(1.0, _metals_in / 1.0e6)))
            _imp_extract = float(min(1.0, 0.30 * len(_active_wars) + 0.08 * _ue_edges + 0.35 * _choke))
            _over_sev = self.atmosphere.overshoot_severity() if hasattr(self.atmosphere, 'overshoot_severity') else max(0.0, 1.0 - float(getattr(self.atmosphere, 'eco_overshoot_omega', 1.0)))
            _evac_share = min(1.0, len(flood_events) / max(1, len(self.world.cities)))
            _top1 = float(_m_diag.get('wealth_top1_share', 0.22))
            _max_lag = max((self.solar_system.get_light_lag_to_home(bid) for bid in self.solar_system.colonies), default=0.0)
            _cur_steel = float(getattr(self.space_economy, 'in_space_steel_price_usd_per_ton', 50000.0))
            _prev_steel = float(getattr(self, '_prev_steel_price', _cur_steel))
            _metal_chg = ((_cur_steel - _prev_steel) / max(1.0, _prev_steel)) if _prev_steel > 0 else 0.0
            self._prev_steel_price = _cur_steel
            # Update 6-axis Overton Windows (single owner: ideology_dynamics.py)
            _op_map = {sid: (sys_s.party_system == 'one_party') for sid, sys_s in self.institutions.systems.items()}
            self.ideology.compute_overton_windows(
                self.world.states,
                psi_global=float(self.sdt.psi),
                overshoot_sev=_over_sev,
                flood_evac_share=_evac_share,
                habitability=float(self.atmosphere.habitability),
                one_party_by_state=_op_map,
                genius_boost=min(1.0, 0.15 * len(getattr(self.orgs_geniuses, 'geniuses', {}))),
                dt=dt_heavy,
            )
            inst_events = self.institutions.step(
                dt_heavy, self.year, self.world.states, self.memetics.memes,
                era_id=self.era.current_id, formal_active=self.era.institutions_active,
                debt_by_state=debt_by_state, r_minus_g_by_state=rg_by_state,
                ecumenopolis_active=bool(getattr(self.world, 'ecumenopolis_active', False)),
                institutional_pillars=_pil,
                psi_global=float(self.sdt.psi),
                gini_global=float(_m_diag.get('gini_proxy', 0.30)),
                omega_eco=float(getattr(self.atmosphere, 'eco_overshoot_omega', 1.0)),
                gdp_growth_g=float(getattr(self.macro, 'planet_growth_g', 0.02)),
                unearned_rent_ratio=_unearned_rent,
                active_wars=_active_wars,
                lineages_engine=self.lineages,
                ideology_engine=self.ideology,
                dual_prior=getattr(self, 'dual_prior', None),
                orgs_geniuses=self.orgs_geniuses,
                top1_share=_top1,
                metal_price_chg=_metal_chg,
                overshoot_sev=_over_sev,
                flood_evac_share=_evac_share,
                habitability=float(self.atmosphere.habitability),
                max_light_lag_min=_max_lag,
            )
            # Batch 13C/14: Update Stone Ecosystem Standing (cached SAT) & Materialist Hegemonic Articulation
            _pd13 = self.institutions.political_dynamics
            self.space_law.evaluate_ecosystem_standing_sat(
                omega_eco=float(getattr(self.atmosphere, 'eco_overshoot_omega', 1.0)),
                rule_of_law=float(_pd13.get('rule_of_law_L', 0.40)),
            )
            self.ideology.update_hegemonic_articulation(
                psi_global=float(self.sdt.psi),
                gini_global=float(_m_diag.get('gini_proxy', 0.30)),
                cloud_rent_share=float(getattr(self.macro, 'planet_cloud_rent', 0.0)),
                mutual_toleration=float(_pd13.get('mutual_toleration', 0.75)),
                expansion_frontier=_exp_frontier,
                imperial_extraction=_imp_extract,
            )
            for ev in inst_events:
                meta = {}
                if 'rule' in ev:
                    meta['statute_code'] = ev['rule'].get('statute_code')
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=ev.get('state_name'),
                    causes=ev.get('causes'),
                    metadata=meta
                )
            tick_events.extend(inst_events)

            # 9. Spatial Econometrics (libpysal spillover & Moran's I) + NetworkX Trade/Alliances
            spatial_events = self.spatial_network.step(dt_heavy, self.world.states, self.geopolitics.relations)
            for ev in spatial_events:
                st_obj = self.world.states[ev['state_id']] if ev['state_id'] < len(self.world.states) else None
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=st_obj.name if st_obj else None,
                    causes=ev.get('causes')
                )

            # 10. Representative Agents & Firms
            self.agents.update(dt_heavy, self.world.cities, self.world.states, self.atmosphere.habitability)

        # 10B. High-Resolution (128x64) Coriolis Atmospheric GCM & Spiral Cyclones
        # Skipped during fast_skip substeps; runs once on the final step of fast_forward.
        if not fast_skip:
            self.atmosphere_gcm.step(
                dt,
                temperature_c=float(self.atmosphere.temperature) - 273.15,
                pressure_atm=float(self.atmosphere.pressure),
                habitability=float(self.atmosphere.habitability),
                fast_skip=False,
            )

        # 11. Geopolitics, Alliances, Wars & Milestones (+ Ecumenopolis & Off-World Sovereign States)
        offworld_pop_now = sum(float(c.population) for c in self.solar_system.colonies.values()) if getattr(self.solar_system, 'colonies', None) else 0.0
        total_sys_pop_now = float(self.sdt.N) + offworld_pop_now
        self.geopolitics.update(dt, self.year, self.atmosphere, self.tech, self.sdt, total_system_pop=total_sys_pop_now)
        self._check_offworld_sovereignty(tick_events)
        if (
            'ecumenopolis' in self.geopolitics.unlocked_milestones
            and not getattr(self.world, 'ecumenopolis_active', False)
        ):
            ecu_ev = self.world.merge_settlements_into_ecumenopolis(self.year)
            if ecu_ev:
                self.geopolitics.log_event(
                    self.year, ecu_ev['type'], ecu_ev['severity'], ecu_ev['msg'],
                    causes=ecu_ev.get('causes')
                )
                tick_events.append(ecu_ev)

        # 12. Batch 2A-D: Multi-Body Solar System, CELSS, Spacers & Space Law
        canon_tech_lvl = float(getattr(self.tech, 'canonical_tech_level', self.tech.total_tech_level))
        if run_heavy_graph_pass and self.era.industrial_habitats_active and (
            'rocketry' in self.tech.unlocked
            or canon_tech_lvl >= 0.85
            or len(self.solar_system.colonies) > 0
        ):
            solar_events = self.solar_system.step(
                dt_heavy, self.year, self.world.states, self.tech,
                geopolitics=self.geopolitics, ideology_engine=self.ideology,
                orgs_engine=self.orgs_geniuses,
                isru_discount_by_body=self.celss.get_isru_dv_discounts(),
                kg=self.kg,
            )
            for ev in solar_events:
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=ev.get('state_name'), causes=ev.get('causes')
                )

            celss_events = self.celss.step(
                dt_heavy, self.year, self.world.states, self.solar_system, self.atmosphere, self.tech,
                orgs_engine=self.orgs_geniuses, emergence_engine=self.emergence, kg=self.kg,
            )
            for ev in celss_events:
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=ev.get('state_name'), causes=ev.get('causes')
                )

            spacer_events = self.spacers.step(
                dt_heavy, self.year, self.world.states, self.solar_system, self.celss,
                self.sdt, self.atmosphere, self.tech,
                ideology_engine=self.ideology, orgs_engine=self.orgs_geniuses, kg=self.kg,
                effective_k=K,
            )
            for ev in spacer_events:
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=ev.get('state_name'), causes=ev.get('causes')
                )

            if run_heavy_graph_pass:
                law_events = self.space_law.step(
                    dt_heavy, self.year, self.world.states, self.solar_system, self.celss,
                    self.spacers, self.tech,
                    geopolitics=self.geopolitics, ideology_engine=self.ideology,
                    orgs_engine=self.orgs_geniuses, emergence_engine=self.emergence, kg=self.kg,
                )
                for ev in law_events:
                    self.geopolitics.log_event(
                        self.year, ev['type'], ev['severity'], ev['msg'],
                        state_name=ev.get('state_name'), causes=ev.get('causes')
                    )
                tick_events.extend(law_events)

        # 13. Batch 1A-B: Socio-Epistemic Ideology, Formal Orgs & Geniuses (gated by Institutional/Classical Era)
        if self.era.formal_orgs_active and run_heavy_graph_pass:
            orbital_lag_by_state = self.solar_system.compute_state_light_lag_pressures(self.world.states)
            lag_by_state = {
                s.id: max(
                    [orbital_lag_by_state.get(s.id, 0.0)]
                    + [o.max_light_lag_min for o in self.orgs_geniuses.organizations.values() if s.id in o.presence_states]
                )
                for s in self.world.states
            }
            # Update flood checks & invalidate urban morphology cache for relocated/flooded cities (D-01)
            for fev in flood_events:
                cid = fev.get('city_id')
                if cid is not None and hasattr(self.urban, 'invalidate_city'):
                    self.urban.invalidate_city(cid)
            ideo_events = self.ideology.step(
                dt_heavy, self.year, self.world.states, self.atmosphere, self.sdt, self.tech,
                kg=self.kg, institutions_mgr=self.institutions,
                light_lag_by_state=lag_by_state,
                celss_scarcity_by_state=self.celss.scarcity_by_state,
                r_minus_g_boost_by_state=self.spacers.r_minus_g_boost_by_state,
                surveillance_boost_by_state=self.spacers.surveillance_boost_by_state,
            )
            for ev in ideo_events:
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=ev.get('state_name'),
                    causes=ev.get('causes')
                )
            tick_events.extend(ideo_events)

            org_events = self.orgs_geniuses.step(
                dt_heavy, self.year, self.world.states, self.tech, self.geopolitics,
                ideology_engine=self.ideology, institutions_mgr=self.institutions, kg=self.kg
            )
            for ev in org_events:
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=ev.get('state_name'),
                    causes=ev.get('causes')
                )
            tick_events.extend(org_events)

        # 14. Batch 1C: Systems Theory, Scaling Laws, Cascades, Hysteresis & Black Swans
        if run_heavy_graph_pass:
            em_events = self.emergence.step(
                dt_heavy, self.year, self.world.states, self.atmosphere, self.sdt, self.tech,
                ideology_engine=self.ideology, orgs_engine=self.orgs_geniuses,
                institutions_mgr=self.institutions, kg=self.kg
            )
            for ev in em_events:
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=ev.get('state_name'),
                    causes=ev.get('causes')
                )
            tick_events.extend(em_events)

        # 14B. Founding Lineages & Emergent Legends (era-appropriate)
        if (not fast_skip) or run_heavy_graph_pass:
            lineage_events = self.lineages.step(
                dt_heavy, self.year, self.sdt.N, self.sdt.psi, self.sdt.W,
                self.atmosphere.habitability, self.atmosphere.temperature,
                self.atmosphere.oxygen, self.atmosphere.habitat_capacity,
                era_id=self.era.current_id,
                tech_unlocked=self.tech.unlocked,
                kg=self.kg,
            )
            for ev in lineage_events:
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    causes=ev.get('causes')
                )
            tick_events.extend(lineage_events)

        # 14C. Microfounded Multi-Settlement Macro, 16-Sector GDP, 13-CPI (100yr Rebase), Sovereign Debt, FX & NK Central Banks
        # Throttled to 10-year intervals during fast_skip substeps; runs every tick in normal play and on final step.
        one_world_active = bool(self.institutions.one_world_gov.get('active', False))
        last_macro_yr = getattr(self, '_last_macro_step_year', -100.0)
        if (not fast_skip) or ((self.year - last_macro_yr) >= 10.0):
            macro_dt = dt if not fast_skip else max(dt, self.year - last_macro_yr if last_macro_yr > -50.0 else dt)
            self._last_macro_step_year = self.year
            macro_events = self.macro.step(
                macro_dt, self.year, self.world, self.atmosphere, self.sdt,
                self.tech, self.era, self.solar_system, self.celss,
                self.institutions, self.orgs_geniuses, self.space_economy,
                fast_skip=fast_skip, one_world_gov_active=one_world_active,
            )
        else:
            macro_events = []
        for ev in macro_events:
            self.geopolitics.log_event(
                self.year, ev['type'], ev['severity'], ev['msg'],
                causes=ev.get('causes'),
            )
        tick_events.extend(macro_events)

        if run_heavy_graph_pass:
            self.economy.step(
                dt_heavy, self.year, self.atmosphere, self.sdt, self.tech,
                self.world, self.solar_system, self.celss, self.spatial_network,
                effective_k=K, macro_engine=self.macro,
            )

        # 14D. Deterministic Solar-System Space Economy (Launch Flywheel, K-Factor, Compute Heat, Gluts & Chokepoints)
        if run_heavy_graph_pass or self.space_economy.launch.dominant_mode == 'pre_orbital':
            space_econ_events = self.space_economy.step(
                dt_heavy, self.year, self.world.states, self.atmosphere, self.sdt,
                self.tech, self.solar_system, self.celss, self.spacers,
                self.space_law, self.ideology, self.orgs_geniuses,
                self.emergence, self.economy, kg=self.kg,
                endogenous_discount_rate=self.macro.planet_discount_rate,
                one_world_gov_active=one_world_active,
            )
            for ev in space_econ_events:
                self.geopolitics.log_event(
                    self.year, ev['type'], ev['severity'], ev['msg'],
                    state_name=ev.get('state_name'),
                    causes=ev.get('causes'),
                )
            tick_events.extend(space_econ_events)

        # 14E. Single unified refresh of Live Equations & Variables Inspector (all 18 cross-domain equations)
        if not fast_skip:
            self.macro.live_equations = self.macro.build_live_equations_snapshot(
                self.atmosphere, self.sdt, self.space_economy,
                institutions=self.institutions,
                space_law=self.space_law,
                ideology=self.ideology,
                atmosphere_gcm=self.atmosphere_gcm,
                tech=self.tech,
            )

        # 15. Batch 3: Auto-Checkpoint Counterfactual Branches & Optional Grounded Narrator
        if self.auto_checkpoints_enabled and tick_events and not fast_skip:
            auto_checkpoint_if_milestone(self, tick_events)
        if not fast_skip:
            self.narrator.step(self, tick_events)

        # 10. Record Time-Series History (throttled smoothly based on timescale)
        hist_step = 1.0 if not fast_skip else max(2.0, dt * 1.5)
        if len(self.chart_history['years']) == 0 or (self.year - self.chart_history['years'][-1]) >= hist_step:
            self.chart_history['years'].append(round(self.year, 1))
            self.chart_history['temperature'].append(round(self.atmosphere.temperature, 1))
            self.chart_history['pressure'].append(round(self.atmosphere.pressure, 2))
            self.chart_history['oxygen'].append(round(self.atmosphere.oxygen * 100, 1))
            self.chart_history['water'].append(round(self.atmosphere.water_liquid * 100, 1))
            self.chart_history['biomass'].append(round(self.atmosphere.biomass * 100, 1))
            self.chart_history['habitability'].append(round(self.atmosphere.habitability * 100, 1))
            self.chart_history['population'].append(round(self.sdt.N / 1.0e6, 3))
            self.chart_history['carrying_capacity'].append(round(K / 1.0e6, 3))
            self.chart_history['instability'].append(round(self.sdt.psi, 3))
            self.chart_history['real_wages'].append(round(self.sdt.W, 3))
            self.chart_history['fiscal_health'].append(round(self.sdt.S, 3))

            # Keep last 150 points for chart smoothness
            if len(self.chart_history['years']) > 150:
                for k in self.chart_history:
                    self.chart_history[k].pop(0)

    def fast_forward(self, years, pause_after=True):
        """
        Headless fast-forward Time-Skip over `years` using coarse substeps and
        throttled heavy graph passes so multi-millennium skips complete in seconds.
        """
        t0 = time.perf_counter()
        target_years = max(0.5, min(100_000.0, float(years)))
        was_running = self.running
        prev_ckpt = self.auto_checkpoints_enabled
        self.running = True
        self.auto_checkpoints_enabled = False

        if target_years <= 25.0:
            sub_dt = 0.5
            heavy_int = 1.0
        elif target_years <= 400.0:
            sub_dt = 1.0
            heavy_int = 200.0
        elif target_years <= 4000.0:
            sub_dt = 5.0
            heavy_int = 1500.0
        elif target_years <= 25000.0:
            sub_dt = 10.0
            heavy_int = 4000.0
        else:
            sub_dt = 25.0
            heavy_int = 8000.0

        remaining = target_years
        steps = 0
        try:
            while remaining > 1e-6:
                dt_now = min(sub_dt, remaining)
                is_last = (remaining - dt_now) <= 1e-6
                # Force a clean full sync on the very final step of the Time-Skip
                self.update(
                    dt_now,
                    fast_skip=(target_years > 25.0 and not is_last),
                    heavy_interval=heavy_int,
                )
                remaining -= dt_now
                steps += 1
        finally:
            self.auto_checkpoints_enabled = prev_ckpt
            self.running = False if pause_after else was_running

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        self.macro.live_equations = self.macro.build_live_equations_snapshot(
            self.atmosphere, self.sdt, self.space_economy,
            institutions=self.institutions,
            space_law=self.space_law,
            ideology=self.ideology,
            atmosphere_gcm=self.atmosphere_gcm,
            tech=self.tech,
        )

        return {
            'status': 'ok',
            'years_skipped': round(target_years, 1),
            'new_year': round(self.year, 1),
            'steps': steps,
            'elapsed_ms': elapsed_ms,
            'population_exact': int(round(self.sdt.N)),
            'unlocked_milestones': sorted(self.geopolitics.unlocked_milestones),
        }

    def _check_offworld_sovereignty(self, tick_events):
        """
        Batch 18A: Lets mature off-world colonies declare independent sovereignty
        when Pi_sov >= 0.72 (driven by low-g divergence, light-lag tau, doctrine fork,
        self-sufficiency, and sponsor instability — zero hard-coded year timers!).
        """
        colonies = getattr(self.solar_system, 'colonies', None) or {}
        if not colonies:
            return
        existing_origins = {getattr(s, 'origin_colony_id', None) for s in self.world.states}
        if len(self.world.states) >= 18:
            return
        from engine.planet import StateFaction
        palette = [
            (56, 189, 248), (168, 85, 247), (52, 211, 153),
            (251, 191, 36), (251, 113, 133), (129, 140, 248),
        ]
        for bid, col in list(colonies.items()):
            if bid in existing_origins or float(getattr(col, 'population', 0.0)) < 50_000.0:
                continue
            tau = float(self.solar_system.get_light_lag_to_home(bid))
            coh = (getattr(self.spacers, 'cohorts', {}) or {}).get(bid)
            low_g = float(getattr(coh, 'low_g_adaptation_index', 0.0)) if coh else 0.0
            hab = (getattr(self.celss, 'habitats', {}) or {}).get(bid)
            self_suff = max(0.0, 1.0 - float(getattr(hab, 'scarcity_index', 0.6))) if hab else 0.3
            c_doc = (getattr(self.tech, 'colony_doctrines', {}) or {}).get(bid, [0.0, 0.0])
            s_doc = (getattr(self.tech, 'polity_doctrines', {}) or {}).get(col.sponsor_polity_id, [0.0, 0.0])
            d_fork = 0.5 * ((c_doc[0] - s_doc[0]) ** 2 + (c_doc[1] - s_doc[1]) ** 2) ** 0.5
            sponsor = next((s for s in self.world.states if s.id == col.sponsor_polity_id), self.world.states[0])
            loyalty = max(0.05, 0.70 - 0.55 * float(getattr(sponsor, 'instability', 0.2)))
            pi_sov = 0.32 * low_g + 0.30 * math.tanh(tau / 20.0) + 0.25 * d_fork + 0.35 * self_suff - 0.35 * loyalty
            if pi_sov < 0.72:
                continue

            new_id = max(s.id for s in self.world.states) + 1
            used_names = {s.name for s in self.world.states}
            pool = [n for n in getattr(self.world, 'STATE_NAMES', []) if n not in used_names]
            new_name = pool[0] if pool else col.name.split()[0].title()
            rgb = palette[new_id % len(palette)]
            new_state = StateFaction(
                state_id=new_id,
                name=new_name,
                color_rgb=rgb,
                capital_coords=(0.5, 0.0),
                body_id=bid,
                origin_colony_id=bid,
                is_offworld_sovereign=True,
                parent_state_id=sponsor.id,
            )
            new_state.population = float(col.population)
            new_state.development = float(max(0.25, sponsor.development * 0.9))
            new_state.instability = float(max(0.08, sponsor.instability * 0.65))
            new_state.environmental_awareness = float(max(0.15, getattr(sponsor, 'environmental_awareness', 0.25)))
            self.world.states.append(new_state)
            self.memetics.init_state_memes([new_state])
            self.institutions.register_sovereign_state(new_state, year=self.year, formal_active=True)
            self.ideology.register_polity(new_state, parent_state_id=sponsor.id)
            existing_origins.add(bid)
            ev = {
                'type': 'offworld_sovereignty',
                'severity': 'critical',
                'state_name': new_name,
                'causes': ['light_lag_isolation', 'spacer_low_g_divergence'],
                'msg': f"OFF-WORLD SOVEREIGNTY: {new_name} (on {col.name}) declared independence from {sponsor.name} (τ={tau:.1f}m, Π_sov={pi_sov:.2f})!",
            }
            self.geopolitics.log_event(self.year, ev['type'], ev['severity'], ev['msg'], state_name=new_name, causes=ev['causes'])
            tick_events.append(ev)
            if hasattr(self, 'kg') and self.kg is not None:
                try:
                    from rdflib import Literal
                    from rdflib.namespace import RDF, RDFS
                    from engine.knowledge_graph import SIM
                    su = SIM[f"State_{new_id}"]
                    self.kg.graph.add((su, RDF.type, SIM.SovereignPolity))
                    self.kg.graph.add((su, RDFS.label, Literal(new_name)))
                    self.kg.graph.add((su, SIM.secededFrom, SIM[f"State_{sponsor.id}"]))
                except Exception:
                    pass
            break  # Max 1 new sovereign per tick for stability

    def get_city_morphology(self, city_id):
        """Returns momepy street graph + urbansim land-use parcels for Deep City Zoom."""
        city = next((c for c in self.world.cities if c.id == city_id), None)
        if not city:
            return None
        state = self.world.states[city.state_id] if city.state_id < len(self.world.states) else None
        stance = state.environmental_stance if state else 0.0
        return self.urban.evaluate_city_morphology(
            city,
            self.atmosphere.sea_level,
            self.atmosphere.habitability,
            self.tech.total_tech_level,
            stance,
        )

    def get_tick_state(self):
        """Lightweight incremental telemetry update (shared by /api/tick and get_full_state)."""
        civ_des = self.memetics.compute_civilization_desired_sliders(self.world.states, self.atmosphere)
        inst_mods = self.institutions.planetary_aggregate_modifiers(self.world.states)
        civ_des['gh'] = round(min(1.0, civ_des['gh'] * inst_mods.get('env_cap_gh', 1.0)), 3)
        civ_des['ox'] = round(min(1.0, civ_des['ox'] * inst_mods.get('env_cap_ox', 1.0)), 3)
        civ_des['wa'] = round(min(1.0, civ_des['wa'] * inst_mods.get('env_cap_wa', 1.0)), 3)
        civ_des['mir'] = round(max(-1.0, min(1.0, civ_des['mir'] * inst_mods.get('env_cap_mir', 1.0))), 3)

        K = max(20.0, getattr(self, 'effective_K', self.atmosphere.carrying_capacity(self.tech.total_tech_level, era_index=self.era.era_index, tech_unlocked=self.tech.unlocked)))
        offworld_pop = sum(float(c.population) for c in self.solar_system.colonies.values()) if getattr(self.solar_system, 'colonies', None) else 0.0
        offworld_mega_cap = float(self.tech.compute_offworld_megastructure_capacity()) if hasattr(self.tech, 'compute_offworld_megastructure_capacity') else 0.0
        total_sys_pop = float(self.sdt.N) + offworld_pop
        system_k = float(K) + offworld_mega_cap
        offworld_share_pct = round(100.0 * offworld_pop / max(1.0, total_sys_pop), 2)

        if not self.macro.live_equations:
            self.macro.live_equations = self.macro.build_live_equations_snapshot(
                self.atmosphere, self.sdt, self.space_economy,
                institutions=self.institutions,
                space_law=self.space_law,
                ideology=self.ideology,
                atmosphere_gcm=self.atmosphere_gcm,
                tech=self.tech,
            )

        return {
            'year': round(self.year, 1),
            'era': self.era.summary_dict(),
            'running': self.running,
            'speed': self.speed,
            'governance_mode': self.governance_mode,
            'autopilot': self.autopilot,
            'autopilot_domains': dict(getattr(self, 'autopilot_domains', {})),
            'autopilot_note': self.autopilot_note,
            'autopilot_adjustments': self.autopilot_adjustments,
            'sliders': self.sliders,
            'civ_desired': civ_des,
            'repo_status': self.repo_status,
            'planetary': {
                'temperature_k': round(self.atmosphere.temperature, 1),
                'temperature_c': round(self.atmosphere.temperature - 273.15, 1),
                'pressure_atm': round(self.atmosphere.pressure, 3),
                'oxygen_pct': round(self.atmosphere.oxygen * 100, 2),
                'water_pct': round(self.atmosphere.water_liquid * 100, 1),
                'biomass_pct': round(self.atmosphere.biomass * 100, 1),
                'co2': round(self.atmosphere.co2, 3),
                'albedo': round(self.atmosphere.albedo, 3),
                'sea_level': round(self.atmosphere.sea_level, 3),
                'habitability_pct': round(self.atmosphere.habitability * 100, 1),
                'habitat_capacity': round(self.atmosphere.habitat_capacity, 1),
                'carrying_capacity': round(K, 0),
                'homeworld_capacity': round(K, 0),
                'offworld_capacity': round(offworld_mega_cap, 0),
                'system_carrying_capacity': round(system_k, 0),
                'resources': self.atmosphere.resources_dict() if hasattr(self.atmosphere, 'resources_dict') else {},
            },
            'resources': self.atmosphere.resources_dict() if hasattr(self.atmosphere, 'resources_dict') else {},
            'cliodynamics': {
                'population': round(self.sdt.N, 2),
                'population_exact': int(round(self.sdt.N)),
                'offworld_population': int(round(offworld_pop)),
                'total_system_population': int(round(total_sys_pop)),
                'offworld_share_pct': offworld_share_pct,
                'elites': round(self.sdt.E, 1),
                'real_wages': round(self.sdt.W, 3),
                'fiscal_health': round(self.sdt.S, 3),
                'instability': round(self.sdt.psi, 3),
                'history_w_n': self.sdt.history_w_n[-60:],
                'history_e_psi': self.sdt.history_e_psi[-60:]
            },
            'technology': self.tech.to_dict(),
            'states': [s.to_dict() for s in self.world.states],
            'cities': [c.to_dict() for c in self.world.cities],
            'agents': self.agents.to_dict(),
            'geopolitics': self.geopolitics.to_dict(),
            'institutions': self.institutions.to_dict(),
            'institutional_modifiers': inst_mods,
            'spatial_network': self.spatial_network.to_dict(self.world.states),
            'knowledge_graph': self.kg.get_summary(),
            'prior_substrate': self.dual_prior.summary_dict() if hasattr(self, 'dual_prior') and self.dual_prior else self.prior.summary_dict(),
            'ideology_dynamics': self.ideology.summary_dict(),
            'orgs_and_geniuses': self.orgs_geniuses.summary_dict(),
            'emergence': self.emergence.summary_dict(),
            'solar_system': self.solar_system.summary_dict(),
            'celss': self.celss.summary_dict(),
            'spacers': self.spacers.summary_dict(),
            'tech_dag': self.tech.dag_summary_dict(),
            'space_law': self.space_law.summary_dict(),
            'narrator': self.narrator.summary_dict(),
            'lineages': self.lineages.summary_dict(),
            'economy': self.economy.summary_dict(),
            'macro': self.macro.summary_dict(),
            'space_economy': self.space_economy.summary_dict(),
            'weather': self.atmosphere_gcm.summary_dict(),
            'ecumenopolis': self.world.ecumenopolis_summary(self.sdt.N),
            'chart_history': self.chart_history,
        }

    def get_full_state(self):
        """Serializes full simulation state including terrain grids for initial load."""
        data = self.get_tick_state()
        data['firms'] = [f.to_dict() for f in self.agents.firms]
        data['cliodynamics']['history_w_n'] = self.sdt.history_w_n
        data['cliodynamics']['history_e_psi'] = self.sdt.history_e_psi
        data['world_meta'] = {
            'w': self.world.w,
            'h': self.world.h,
            'elevation': self.world.elevation.tolist(),
            'biome_grid': self.world.biome_grid.tolist(),
            'state_grid': self.world.state_grid.tolist()
        }
        return data
