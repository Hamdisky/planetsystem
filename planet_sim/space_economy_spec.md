# Solar-System Space Economy Specification (`space_economy_spec.md`)

> **Corpus Provenance**: Distilled deterministically from all **23 transcripts** in `isaac_arthur_space_economies/` and coupled to the archived SVD semantic substrate `prior_embeddings/runs/isaac_arthur_space_economies_20261214_222932` (`227` concept chunks $\times$ `128` dimensions, 8 traditions, 6 structural axes).
> **Runtime Guarantee**: 100% Torch-Free, **Zero LLM calls** inside simulation ticks. Machine-readable parameter defaults and bounds live in `planet_sim/space_economy_spec.json` and are loaded directly by `planet_sim/space_economy.py`.

---

## 1. Gravity-Well Asymmetry & Shadow Price of Planetary Launch

Planetary gravity wells create extreme asymmetric barriers governed by the Tsiolkovsky rocket equation:

$$R = \frac{m_0}{m_f} = \exp\!\left(\frac{\Delta v}{I_{sp}\,g_0}\right)$$

* **$\Delta v$ Disparities**: Lifting mass from a $1.0g$ homeworld (Qamar/Earth) requires $\sim 9.3\text{–}9.5\text{ km/s}$ to Low Orbit (LEO), $\sim 12.0\text{ km/s}$ to Geostationary Orbit (GEO), and $11.2\text{ km/s}$ surface escape—consuming $\sim 17\text{ tons}$ of $\text{LH}_2$ fuel for a reference mission that needs only $\sim 1\text{ ton}$ from a $0.17g$ airless moon ($1.6\text{ km/s}$ to Low Lunar Orbit, $2.4\text{ km/s}$ lunar escape, and $\sim 0.25\text{ km/s}$ across weak-stability boundaries to EML-1/NRHO).
* **NEA vs. Main Belt Penalty**: At $I_{sp} = 450\text{ s}$ ($\text{LOX}/\text{LH}_2$), returning ore from a Near-Earth Asteroid ($\Delta v \approx 5.0\text{ km/s}$) requires mass ratio $R \approx 2.9$ ($\sim 1.9\text{ t}$ propellant per ton delivered), whereas Main Belt return ($\Delta v \approx 15.0\text{ km/s}$) balloons to $R \approx 20$ ($\sim 19\text{ t}$ propellant per ton—an order-of-magnitude fuel penalty plus multi-year transit lockup).
* **Shadow Price Benchmarks & Megastructure Paradox**: Partially reusable heavy lift sets an initial orbital shadow price near $\$2.0\text{M/ton}$ (vs. early lunar surface delivery at $\sim \$1.2\text{M/kg}$ and mature in-space structural steel at $\$10,000/\text{ton}$). Ultra-cheap Earth launch megastructures erode Lunar ISRU's raw launch-cost shield while triggering an immediate demand explosion in orbital habitats, shipyards, and tourism.

| Parameter | Units | Default | `[Min, Max]` | Source Episodes | Target Hook |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `dv_earth_to_leo_kms` | `km/s` | `9.4` | `[8.8, 10.2]` | *Reusable Rockets*; *Roads to Orbit*; *The Moon Economy* | `space_economy.py::compute_gravity_well_shadow_prices` |
| `dv_earth_to_geo_kms` | `km/s` | `12.0` | `[11.2, 13.5]` | *How the Moon Becomes...*; *The Moon Economy*; *Space Elevators* | `space_economy.py::compute_gravity_well_shadow_prices` |
| `dv_earth_escape_kms` | `km/s` | `11.2` | `[10.8, 11.6]` | *How the Moon Becomes...*; *Roads to Orbit*; *Space Elevators* | `solar_system_engine.py::compute_transfer_window` |
| `dv_lunar_surface_to_orbit_kms` | `km/s` | `1.6` | `[1.5, 1.9]` | *How the Moon Becomes...*; *The Moon Economy*; *Great Lunar Boom* | `space_economy.py::compute_k_factor_and_arbitrage` |
| `dv_lunar_escape_kms` | `km/s` | `2.4` | `[2.2, 2.6]` | *How the Moon Becomes...*; *Factories on the Moon* | `solar_system_engine.py::CelestialBody.escape_dv_kms` |
| `dv_l1_nrho_stationkeeping_kms` | `km/s` | `0.25` | `[0.05, 0.65]` | *The Moon Economy*; *Orbital Shipyards* | `space_economy.py::_build_logistics_graph` |
| `isp_chemical_hydrolox_sec` | `s` | `450.0` | `[310, 465]` | *The Space Mining Boom*; *ISRU* | `space_economy.py::tsiolkovsky_mass_ratio` |
| `dv_nea_return_kms` | `km/s` | `5.0` | `[3.2, 7.5]` | *The Space Mining Boom*; *Life As An Asteroid Miner* | `space_economy.py::compute_mining_economics` |
| `dv_main_belt_return_kms` | `km/s` | `15.0` | `[11.5, 18.5]` | *The Space Mining Boom*; *Life As An Asteroid Miner* | `space_economy.py::compute_mining_economics` |
| `benchmark_heavy_lift_launch_cost_usd_per_ton` | `USD/ton` | `2.0e6` | `[3e5, 7e6]` | *The Space Mining Boom*; *Reusable Rockets* | `space_economy.py::LaunchArchitectureState` |
| `benchmark_early_lunar_surface_delivery_usd_per_ton` | `USD/ton` | `1.2e9` | `[5.08e7, 1.5e9]` | *How the Moon Becomes...*; *Factories on the Moon* | `space_economy.py::compute_k_factor_and_arbitrage` |
| `mature_in_space_bulk_steel_usd_per_ton` | `USD/ton` | `10000` | `[2500, 3e5]` | *The Space Mining Boom*; *Why the Future Will Be Built in Space* | `space_economy.py::compute_mining_economics` |

---

## 2. Reusability–Traffic–Turnaround Flywheel

Recovery alone is not transportation; economic reuse requires rapid turnaround:

$$C_{\text{flight}} = \frac{C_{\text{mfg}}}{N_{\text{flights}}} + C_{\text{refurb}} + C_{\text{payload\_penalty}} + \frac{C_{\text{pad\_fixed}}}{F_{\text{annual}}}$$

* **Amortization vs. Penalty**: A $\$60\text{M}$ booster flown 30 times drops hardware amortization to $\$2\text{M/flight}$, easily beating a $\$3\text{M}$ refurbishment + $\$5\text{M}$ lost-payload penalty—whereas Space Shuttle-style 55-day tile/saltwater overhauls consume the savings.
* **$v^2$ Reentry Asymmetry & Tower Catch**: First stages separate suborbitally at much lower kinetic energy ($\frac{1}{2}mv^2$), whereas orbital upper stages ($v \approx 8\text{ km/s}$) dissipate $>12\times$ specific thermal energy. Ground **Catch Towers** ("chopsticks") remove deadweight landing legs from every ascent and double as stacking cranes, accelerating cadence at the cost of concentrating single-pad catastrophic failure risk. High-$\Delta v$ one-way deep-space probes remain persistently expendable.

| Parameter | Units | Default | `[Min, Max]` | Source Episodes | Target Hook |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `booster_manufacturing_cost_musd` | `M_USD` | `60.0` | `[10, 250]` | *Reusable Rockets_The Gateway to Space.txt* | `space_economy.py::step_launch_flywheel` |
| `booster_refurbishment_cost_musd` | `M_USD` | `3.0` | `[0.25, 25]` | *Reusable Rockets_The Gateway to Space.txt* | `space_economy.py::step_launch_flywheel` |
| `reusable_payload_penalty_opportunity_musd` | `M_USD` | `5.0` | `[0.5, 20]` | *Reusable Rockets_The Gateway to Space.txt* | `space_economy.py::step_launch_flywheel` |
| `upper_stage_v2_reentry_energy_ratio` | `ratio` | `12.5` | `[4.0, 25.0]` | *Reusable Rockets_The Gateway to Space.txt* | `space_economy.py::step_launch_flywheel` |
| `tower_catch_turnaround_multiplier` | `mult` | `1.45` | `[1.0, 2.5]` | *Reusable Rockets*; *Space Elevators* | `space_economy.py::step_launch_flywheel` |
| `deep_space_expendable_probe_share` | `fraction` | `0.14` | `[0.02, 0.60]` | *Reusable Rockets_The Gateway to Space.txt* | `space_economy.py::LaunchArchitectureState` |

---

## 3. Infrastructure Bootstrapping & Multi-Modal Logistics ("Dual Space Architecture")

Fixed-infrastructure launchers transfer engine mass onto stationary grids governed by escape potential energy ($E_{\text{esc}} = \frac{1}{2}v_e^2 \approx 62.5\text{ MJ/kg} \approx 17.4\text{ kWh/kg}$, raw electricity $<\$5/\text{kg}$) and track length scaling $d = \frac{v^2}{2a}$:

* **Sequential & Complementary Stack ("Dual Space Architecture")**: Lunar mass drivers ($20\text{–}100g$ cargo tracks), skyhooks/rotovators, launch loops, space elevators (extending to $2\times\text{GEO}$ yields $6.0\text{ km/s}$ tip velocity vs. $2.2\text{ km/s}$ orbital speed for "free" interplanetary $\Delta v$), and orbital rings require massive annual tonnage throughput ($Q \ge Q_{\text{amort}}$) to amortize capex. Even after megastructures mature, reusable rockets retain a permanent complementary share (`~18%`) for rapid response, inclined LEO planes, and emergency sorties.

| Parameter | Units | Default | `[Min, Max]` | Source Episodes | Target Hook |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `ideal_earth_escape_specific_energy_mj_per_kg` | `MJ/kg` | `62.5` | `[31, 65]` | *Roads to Orbit*; *How the Moon Becomes...*; *Space Elevators* | `space_economy.py::evaluate_megastructure_amortization` |
| `mass_driver_accel_g_limit` | `g` | `25.0` | `[3, 500]` | *How the Moon Becomes...*; *Roads to Orbit* | `space_economy.py::evaluate_megastructure_amortization` |
| `megastructure_amortization_throughput_tons_yr` | `tons/yr` | `250000` | `[1.5e4, 1e7]` | *Roads to Orbit*; *Space Elevators*; *Orbital Shipyards* | `space_economy.py::evaluate_megastructure_amortization` |
| `space_elevator_2x_geo_whip_dv_kms` | `km/s` | `3.8` | `[1.5, 6.0]` | *Space Elevators_What It Would Actually Cost to Build One.txt* | `space_economy.py::evaluate_megastructure_amortization` |
| `dual_space_architecture_rocket_floor_share` | `fraction` | `0.18` | `[0.05, 0.50]` | *Space Elevators*; *Orbital Shipyards*; *How the Moon Becomes...* | `space_economy.py::LaunchArchitectureState` |

---

## 4. ISRU, Propellant Arbitrage ($K$-Factor), & Industrial Symbiosis

Cis-lunar unit economics pivot on the **$K$-factor**:

$$K_{\text{factor}} = \frac{C_{\text{delivered\_orbital\_ISRU}}}{C_{\text{Earth\_launch}}}$$

* **"Sell Propellant First"**: When $K_{\text{factor}} < 1.0$, tugs refuel at LEO/NRHO/EML-1 depots from lunar polar water-ice and molten-regolith electrolysis oxygen ($\sim 85\%$ of hydrolox mass is $\text{LOX}$, liberated automatically as a byproduct of smelting regolith iron/aluminum/silicon).
* **Stoichiometric Volatile Symbiosis**: Inner rocky bodies are nitrogen-poor; importing outer-system/cometary ammonia ($\text{NH}_3$) and reacting it with smelting byproduct oxygen ($2\,\text{NH}_3 + 1.5\,\text{O}_2 \rightarrow \text{N}_2 + 3\,\text{H}_2\text{O}$) simultaneously manufactures habitat buffer $\text{N}_2$ (`0.822 kg/kg NH3`) and potable/cooling water (`1.588 kg/kg NH3`), while high-complexity/low-mass chips & catalysts (`~3%` vitamin mass) continue importing from Qamar.

| Parameter | Units | Default | `[Min, Max]` | Source Episodes | Target Hook |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `cislunar_k_factor_crossover` | `ratio` | `1.0` | `[0.10, 3.0]` | *The Moon Economy*; *ISRU* | `space_economy.py::compute_k_factor_and_arbitrage` |
| `regolith_smelting_oxygen_byproduct_fraction` | `kg/kg` | `0.42` | `[0.25, 0.65]` | *ISRU*; *The Space Mining Boom*; *Factories on the Moon* | `space_economy.py::step_isru_and_volatile_symbiosis` |
| `ammonia_oxidation_n2_yield_ratio` | `kg/kg` | `0.822` | `[0.70, 0.824]` | *Comet Mining*; *Atmospheric Mining*; *Terraforming the Asteroids* | `space_economy.py::step_isru_and_volatile_symbiosis` |
| `earth_high_complexity_import_mass_fraction` | `fraction` | `0.03` | `[0.002, 0.25]` | *Colonial Economies*; *Factories on the Moon*; *ISRU* | `space_economy.py::compute_k_factor_and_arbitrage` |

---

## 5. Value–Mass Inversion, Loss-Leader Bootstrapping, & Market-Glut Paradoxes

* **Loss-Leader Bootstrapping**: High-value/low-mass orbital goods (zero-g semiconductors, ZBLAN fiber, orbital AI compute, and initial NEA gold/PGM pods priced at $\$62\text{M/t}$ FOB departure vs. $\$124\text{M/t}$ spot and $\$40\text{M/t}$ cost) pay for early refining & tug infrastructure.
* **Market-Glut Compression & Paraterraforming**: Routine asteroid PGM deliveries compress precious-metal prices asymptotically toward marginal extraction + pod cost, pivoting space mining to its true trillion-dollar prize: in-orbit structural steel (`$10k/t`), water, and phosphorus. Depleted asteroid/lunar mines avert ghost-town collapse by paraterraforming excavated caverns and slag shields into permanent habitat real estate.

| Parameter | Units | Default | `[Min, Max]` | Source Episodes | Target Hook |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `nea_gold_spot_price_musd_per_ton` | `M_USD/t` | `124.0` | `[15, 180]` | *The Space Mining Boom* | `space_economy.py::compute_mining_economics` |
| `precious_metal_glut_scale_tons_yr` | `tons/yr` | `450.0` | `[50, 5000]` | *The Space Mining Boom*; *Life As An Asteroid Miner* | `space_economy.py::compute_mining_economics` |
| `paraterraforming_conversion_rate` | `1/yr` | `0.035` | `[0.005, 0.12]` | *Terraforming the Asteroids*; *Life As An Asteroid Miner*; *Great Lunar Boom* | `space_economy.py::compute_mining_economics` |

---

## 6. Energy–Compute–Waste-Heat Coupling & Time-vs.-$\Delta v$ Trade-offs

* **Radiator Ceiling & Co-Located Solar Compute**: Space is an insulator, not cold; every watt of 24/7 orbital solar compute or smelting must be radiated as infrared heat ($Q_{\text{rad}} = \epsilon \sigma A T^4$). Co-locating AI training/batch compute beside orbital solar arrays within $\sim 1\text{ s}$ light-lag offloads terrestrial power/water grids without requiring microwave ground-beaming.
* **Time-vs.-$\Delta v$ Tiers & Light-Lag Labor**: Commerce stratifies into fast crew/rescue chemical-NTR lanes, scheduled **Aldrin Cyclers** (permanently amortizing heavy radiation shielding), and slow ballistic/megafreighter bulk ice haulers (`2 gigatons` over a decade). Beyond $\sim 3\text{ s}$ two-way light-lag, real-time telepresence yields to autonomous robotics and local Spacer crews.

| Parameter | Units | Default | `[Min, Max]` | Source Episodes | Target Hook |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `radiator_heat_rejection_kw_per_m2` | `kW/m^2` | `0.42` | `[0.15, 1.80]` | *Why Data Centers in Space...*; *The Dyson Sphere Economy* | `space_economy.py::step_orbital_compute_and_heat` |
| `terrestrial_datacenter_grid_share` | `fraction` | `0.045` | `[0.02, 0.28]` | *Why Data Centers in Space Could Launch a New Space Economy.txt* | `space_economy.py::step_orbital_compute_and_heat` |
| `lunar_night_storage_penalty_days` | `days` | `14.0` | `[0.04, 15.0]` | *How the Moon Becomes...*; *The Moon Economy* | `celss_thermodynamics.py::_compute_eroi_and_power` |
| `telepresence_light_lag_cutoff_sec` | `s` | `3.0` | `[0.5, 10.0]` | *Jobs In Space*; *The Moon Economy*; *Why Data Centers...* | `spacer_demographics.py::SpacerDemographicsEngine.step` |
| `cycler_and_megafreighter_fuel_saving_factor` | `fraction` | `0.22` | `[0.05, 0.65]` | *Buzz Aldrin's Cyclers*; *The Dyson Sphere Economy* | `space_economy.py::solve_multimodal_trade_flows` |

---

## 7. Institutional Scale, Chokepoint Monopolies, & Post-Scarcity Migration

* **Chokepoint Monopolies vs. Exit Rights**: Multi-decade payback and zero-margin life-support reliability select for chartered megacorporations, state-corporate hybrids, or *Waqf*/utopian trusts. When an operator monopolizes breathable air, water, docking rings, or mass drivers—or pays workers in company scrip—Z3/SAT basic-structure invariants and common-carrier charters adjudicate trust-busting vs. secession/strikes.
* **Post-Scarcity Scarcity Migration & Black Markets**: Even in a Dyson-scale post-scarcity economy where raw sunlight and steel are effectively free, scarcity migrates to **positional and non-material goods**: prime orbital slots (GEO, EML-1), time, human attention, verified provenance/human authorship, compute priority, and legitimacy—driving post-scarcity black markets in unthrottled AI compute enclaves, unauthorized bioforming, and provenance arbitrage.

| Parameter | Units | Default | `[Min, Max]` | Source Episodes | Target Hook |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `chokepoint_monopoly_rent_ceiling` | `fraction` | `0.38` | `[0.05, 0.75]` | *Megacorporations in Space*; *Colonial Economies*; *The Moon Economy* | `space_economy.py::verify_space_economy_invariants_sat` |
| `autarky_hoarding_inflation_gain` | `mult` | `0.45` | `[0.10, 1.20]` | *Colonial Economies*; *Megacorporations in Space* | `economy_cpi.py::EconomyCPIEngine.step` |
| `post_scarcity_positional_weight` | `fraction` | `0.65` | `[0.05, 0.95]` | *Economics of a Post Scarcity Universe*; *Post Scarcity Black Markets*; *Dyson Sphere Economy* | `space_economy.py::step_post_scarcity_and_black_markets` |
| `post_scarcity_black_market_elasticity` | `mult` | `0.52` | `[0.10, 1.25]` | *Post Scarcity Black Markets*; *Economics of a Post Scarcity Universe* | `space_economy.py::step_post_scarcity_and_black_markets` |
